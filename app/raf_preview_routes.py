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


@raf_preview_router.post('/annotation/camera-metadata')
async def camera_metadata(file: UploadFile = File(...)):
    """Extract available JPEG/RAF camera tags in memory without registering a file.

    ExifTool is preferred for Fujifilm maker notes; Pillow is a JPEG fallback.
    Unknown values remain absent rather than being invented.
    """
    import json
    import shutil
    import subprocess
    from PIL import Image, ExifTags

    name = (file.filename or '').lower()
    if not name.endswith(('.raf', '.jpg', '.jpeg')):
        raise HTTPException(415, 'Expected JPEG or RAF')
    raw = await file.read(220 * 1024 * 1024 + 1)
    if not raw or len(raw) > 220 * 1024 * 1024:
        raise HTTPException(413, 'Invalid image size')
    tags = {}
    if shutil.which('exiftool'):
        try:
            result = subprocess.run(['exiftool', '-json', '-n', '-'], input=raw,
                                    capture_output=True, timeout=30, check=True)
            tags = json.loads(result.stdout)[0]
        except (ValueError, IndexError, subprocess.SubprocessError):
            tags = {}
    if not tags and name.endswith(('.jpg', '.jpeg')):
        try:
            with Image.open(BytesIO(raw)) as image:
                tags = {ExifTags.TAGS.get(k, str(k)): v for k, v in image.getexif().items()}
        except Exception:
            pass
    def first(*names):
        for key in names:
            value = tags.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
        return None
    # CameraInfo.Focus is populated only if a focus-distance tag exists.
    fields = {
        'Manufacturer': first('Make'),
        'CameraModel': first('Model'),
        'ISO': first('ISO', 'ISOSetting'),
        'Focus': first('FocusDistance', 'SubjectDistance'),
        'ExposureTime': first('ExposureTime'),
        'FlashMode': first('Flash', 'FlashMode'),
        'FocalLength': first('FocalLength'),
        'Objective': first('LensModel', 'Lens', 'LensID'),
        'Extension': first('ExtensionTube', 'LensExtender', 'Converter'),
    }
    if fields['FocalLength']:
        import re
        match = re.search(r'\d+(?:\.\d+)?', fields['FocalLength'])
        fields['FocalLength'] = match.group(0) if match else None
    return {'fields': {k: v for k, v in fields.items() if v is not None},
            'metadataAvailable': bool(tags)}
