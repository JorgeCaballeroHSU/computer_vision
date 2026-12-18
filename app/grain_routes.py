"""GrainLens morphology API. Reuses registered Sample images and the PSD database.

No uploaded photograph copies or independent image registry are created.
Each polygon change is an immutable revision; deletion is a tombstone.
"""
import io
import json
import math
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

class GrainPayload(BaseModel):
    grain_key: str | None = None
    points: list[list[float]] = Field(min_length=3, max_length=10000)
    visibility: Literal['COMPLETE','PARTIAL','UNCERTAIN'] = 'COMPLETE'
    expected_revision: int | None = Field(default=None, ge=0)

class StatusPayload(BaseModel):
    status: Literal['IN_PROGRESS','COMPLETED']
    expected_revision: int = Field(ge=0)

class RevisionPayload(BaseModel):
    expected_revision: int = Field(ge=1)

def create_grain_router(database_file: str) -> APIRouter:
    """Build routes against the same database path as the main FastAPI app."""
    router = APIRouter(prefix='/grain-morphology', tags=['Kornformanalyse'])
    @contextmanager
    def connect():
        db=sqlite3.connect(database_file,timeout=30)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            yield db
        finally:
            db.close()
    def sample(db, sid):
        row=db.execute('SELECT SampleID, DatasetID, PreparedSampleID, Label, FilePath FROM Sample WHERE SampleID=?',(sid,)).fetchone()
        if row is None: raise HTTPException(404,'Fotografie nicht gefunden')
        return dict(row)
    def annotation(db,sid,create=False):
        sample(db,sid)
        row=db.execute('SELECT * FROM GrainAnnotationSet WHERE SampleID=?',(sid,)).fetchone()
        if row is None and create:
            db.execute('INSERT INTO GrainAnnotationSet(SampleID) VALUES(?)',(sid,))
            row=db.execute('SELECT * FROM GrainAnnotationSet WHERE SampleID=?',(sid,)).fetchone()
        return dict(row) if row else None
    @router.get('/photographs')
    def photographs(dataset_id:int=0, mixture_id:int=0):
        """List registered photographs only, including annotation state."""
        with connect() as db:
            rows=db.execute('''SELECT S.SampleID,S.DatasetID,S.PreparedSampleID,S.Label,
                A.Status, A.Revision AS AnnotationRevision,
                (SELECT COUNT(*) FROM GrainInstance G WHERE G.AnnotationSetID=A.AnnotationSetID
                    AND G.IsCurrent=1 AND G.IsDeleted=0) AS GrainCount
                FROM Sample S LEFT JOIN GrainAnnotationSet A ON A.SampleID=S.SampleID
                WHERE (?=0 OR S.DatasetID=?) AND (?=0 OR S.PreparedSampleID=?)
                ORDER BY S.SampleID''',(dataset_id,dataset_id,mixture_id,mixture_id)).fetchall()
            return [dict(r) for r in rows]
    @router.get('/photographs/{sample_id}/preview')
    def preview(sample_id:int):
        """Serve a browser-readable preview from the registered image path.

        RAF decoding is performed on the server; the original file is unchanged.
        """
        with connect() as db: row=sample(db,sample_id)
        path=Path(row['FilePath'])
        if not path.is_file(): raise HTTPException(404,'Registrierte Bilddatei fehlt')
        try:
            from PIL import Image,ImageOps
            if path.suffix.lower()=='.raf':
                import rawpy
                with rawpy.imread(str(path)) as raw:
                    rgb=raw.postprocess(use_camera_wb=True,output_bps=8)
                image=Image.fromarray(rgb)
            else:
                with Image.open(path) as source:
                    image=ImageOps.exif_transpose(source).convert('RGB')
            # Preserve full-resolution coordinates for polygon traceability.
            buf=io.BytesIO();image.save(buf,format='JPEG',quality=90)
            return Response(buf.getvalue(),media_type='image/jpeg')
        except ImportError as exc:
            raise HTTPException(503,'Bilddekodierung benötigt Pillow und für RAF rawpy') from exc
        except Exception as exc:
            raise HTTPException(422,'Fotografie konnte nicht dekodiert werden') from exc
    @router.get('/photographs/{sample_id}/annotations')
    def read_annotations(sample_id:int):
        with connect() as db:
            a=annotation(db,sample_id)
            if a is None:return {'sample_id':sample_id,'status':'NOT_STARTED','revision':0,'grains':[]}
            rows=db.execute('''SELECT GrainKey,Revision,PolygonJSON,Visibility,Source,CreatedAt
                FROM GrainInstance WHERE AnnotationSetID=? AND IsCurrent=1 AND IsDeleted=0
                ORDER BY GrainInstanceRevisionID''',(a['AnnotationSetID'],)).fetchall()
            return {'sample_id':sample_id,'status':a['Status'],'revision':a['Revision'],
                'grains':[{'grain_key':r['GrainKey'],'revision':r['Revision'],
                    'points':json.loads(r['PolygonJSON']),'visibility':r['Visibility'],
                    'source':r['Source'],'updated_at':r['CreatedAt']} for r in rows]}
    @router.post('/photographs/{sample_id}/grains')
    def save_grain(sample_id:int,payload:GrainPayload):
        """Create or revise one grain, preserving prior polygon revisions."""
        pts=payload.points
        if any(len(p)!=2 or any(not math.isfinite(x) or x<0 for x in p) for p in pts):
            raise HTTPException(422,'Ungültige Polygonkoordinaten')
        area=abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts))))/2
        if area<1:raise HTTPException(422,'Polygonfläche zu klein')
        with connect() as db:
            db.execute('BEGIN IMMEDIATE')
            a=annotation(db,sample_id,True)
            key=payload.grain_key or uuid.uuid4().hex
            old=db.execute('''SELECT Revision FROM GrainInstance WHERE AnnotationSetID=? AND GrainKey=? AND IsCurrent=1''',(a['AnnotationSetID'],key)).fetchone()
            if old is None and payload.grain_key:raise HTTPException(404,'Korn nicht gefunden')
            if old is not None and payload.expected_revision!=old['Revision']:
                raise HTTPException(409,'Korn wurde zwischenzeitlich geändert')
            if old is not None:
                db.execute('UPDATE GrainInstance SET IsCurrent=0 WHERE AnnotationSetID=? AND GrainKey=? AND IsCurrent=1',(a['AnnotationSetID'],key))
            revision=old['Revision']+1 if old else 1
            db.execute('''INSERT INTO GrainInstance(AnnotationSetID,GrainKey,Revision,PolygonJSON,Visibility,Source)
                VALUES(?,?,?,?,?,?)''',(a['AnnotationSetID'],key,revision,json.dumps(pts),payload.visibility,'CORRECTED' if old else 'MANUAL'))
            db.execute('''UPDATE GrainAnnotationSet SET Revision=Revision+1,Status='IN_PROGRESS',UpdatedAt=CURRENT_TIMESTAMP WHERE AnnotationSetID=?''',(a['AnnotationSetID'],))
            db.commit()
            return {'grain_key':key,'revision':revision}
    @router.delete('/photographs/{sample_id}/grains/{grain_key}')
    def delete_grain(sample_id:int,grain_key:str,payload:RevisionPayload):
        with connect() as db:
            db.execute('BEGIN IMMEDIATE')
            a=annotation(db,sample_id)
            if a is None:raise HTTPException(404,'Annotation nicht gefunden')
            old=db.execute('''SELECT * FROM GrainInstance WHERE AnnotationSetID=? AND GrainKey=? AND IsCurrent=1 AND IsDeleted=0''',(a['AnnotationSetID'],grain_key)).fetchone()
            if old is None:raise HTTPException(404,'Korn nicht gefunden')
            if old['Revision']!=payload.expected_revision:raise HTTPException(409,'Korn wurde zwischenzeitlich geändert')
            db.execute('UPDATE GrainInstance SET IsCurrent=0 WHERE GrainInstanceRevisionID=?',(old['GrainInstanceRevisionID'],))
            db.execute('''INSERT INTO GrainInstance(AnnotationSetID,GrainKey,Revision,PolygonJSON,Visibility,Source,IsDeleted)
                VALUES(?,?,?,?,?,?,1)''',(a['AnnotationSetID'],grain_key,old['Revision']+1,old['PolygonJSON'],old['Visibility'],'CORRECTED'))
            db.execute('''UPDATE GrainAnnotationSet SET Revision=Revision+1,Status='IN_PROGRESS',UpdatedAt=CURRENT_TIMESTAMP WHERE AnnotationSetID=?''',(a['AnnotationSetID'],))
            db.commit()
            return {'success':True}
    @router.put('/photographs/{sample_id}/status')
    def set_status(sample_id:int,payload:StatusPayload):
        with connect() as db:
            db.execute('BEGIN IMMEDIATE')
            a=annotation(db,sample_id,True)
            if a['Revision']!=payload.expected_revision:raise HTTPException(409,'Annotation wurde zwischenzeitlich geändert')
            db.execute('''UPDATE GrainAnnotationSet SET Status=?,Revision=Revision+1,UpdatedAt=CURRENT_TIMESTAMP
                WHERE AnnotationSetID=?''',(payload.status,a['AnnotationSetID']))
            db.commit()
            return {'status':payload.status,'revision':a['Revision']+1}
    return router
