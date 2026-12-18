"""FastAPI routes for per-project preprocessing settings.

Register with app.include_router(processing_router) in main.py. Database path
comes from GRAINLENS_DB_FILE, which must match the main application's DB path.
"""
import os
import sqlite3
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.Preprocessing.ProcessingConfig import load, save, validate

processing_router = APIRouter()

class ProcessingRequest(BaseModel):
    """Full configuration for one existing dataset."""
    DatasetID: int = Field(gt=0)
    settings: dict

def _database_path():
    """Use the same SQLite database as the main application."""

    name = os.environ.get(
        'PSD_DATABASE_PATH',
        str(Path(__file__).resolve().parent.parent / 'database' / 'database.db')
    )

    if not Path(name).is_file():
        raise HTTPException(503, f'Database not found: {name}')

    return name

def _project_exists(conn, dataset_id):
    return conn.execute('SELECT 1 FROM Dataset WHERE DatasetID=?', (dataset_id,)).fetchone() is not None

@processing_router.get('/preprocessing/config/{dataset_id}')
def read_preprocessing(dataset_id: int):
    """Read the selected project's saved preprocessing configuration."""
    path = _database_path()
    with sqlite3.connect(path) as conn:
        if not _project_exists(conn, dataset_id):
            raise HTTPException(404, 'Project not found')
    return load(path, dataset_id)

@processing_router.post('/preprocessing/config')
def write_preprocessing(request: ProcessingRequest):
    """Allow configuration before any sample/derived records are registered."""
    path = _database_path()
    try:
        settings = validate(request.settings)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    with sqlite3.connect(path, timeout=30, isolation_level=None) as conn:
        conn.execute('BEGIN IMMEDIATE')
        try:
            if not _project_exists(conn, request.DatasetID):
                raise HTTPException(404, 'Project not found')
            # Conservative lock: avoid changing preprocessing after photographs
            # have been registered, even if preprocessing job metadata is absent.
            if conn.execute('SELECT 1 FROM Sample WHERE DatasetID=? LIMIT 1', (request.DatasetID,)).fetchone():
                raise HTTPException(409, 'Configuration locked after photograph registration')
            result = save(path, request.DatasetID, settings)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return {'success': True, 'settings': result}
