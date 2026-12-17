"""In-memory Fujifilm RAF preview route for the GrainLens annotation page.

Register with ``app.include_router(raf_preview_router)`` in main.py.
The original file is neither saved nor modified by this preview endpoint.
"""
from io import BytesIO

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

raf_preview_router = APIRouter()


@raf_preview_router.post('/annotation/raf-preview')
async def raf_preview(file: UploadFile = File(...)):
    """Decode a RAF upload to a small JPEG preview entirely in memory."""
    if not (file.filename or '').lower().endswith('.raf'):
        raise HTTPException(status_code=415, detail='Expected a .raf file')
    try:
        import rawpy
        from PIL import Image
        raw_bytes = await file.read()
        with rawpy.imread(BytesIO(raw_bytes)) as raw:
            rgb = raw.postprocess(use_camera_wb=True, output_bps=8)
        image = Image.fromarray(rgb)
        image.thumbnail((1600, 1200))
        output = BytesIO()
        image.save(output, format='JPEG', quality=85)
        return Response(content=output.getvalue(), media_type='image/jpeg', headers={'Cache-Control': 'no-store'})
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f'Unable to decode RAF preview: {type(exc).__name__}') from exc
