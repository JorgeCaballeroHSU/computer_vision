"""Read original JPEG or Fujifilm RAF without altering the source file.

RAW demosaicing is explicitly defined here. Verify the rawpy/LibRaw version and
GFX100 II compatibility with a real RAF before using derived records for research.
"""
import json
import subprocess
from pathlib import Path
import numpy as np
import tensorflow as tf

RAW_PARAMETERS = {'use_camera_wb': True, 'no_auto_bright': True,
                  'gamma': (1, 1), 'output_bps': 16}

def decode(path):
    """Convert a source image to the established RGB float32 [0,1] convention."""
    if Path(path).suffix.lower() == '.raf':
        try:
            import rawpy
        except ImportError as exc:
            raise RuntimeError('RAF decoding requires rawpy: pip install rawpy') from exc
        with rawpy.imread(str(path)) as raw:
            rgb = raw.postprocess(**RAW_PARAMETERS)
        return tf.convert_to_tensor(rgb.astype(np.float32) / 65535.0)
    return tf.image.convert_image_dtype(
        tf.image.decode_jpeg(tf.io.read_file(str(path)), channels=3), tf.float32)

def metadata(path):
    """Extract acquisition fields via ExifTool; fallback to Pillow for JPEG."""
    try:
        run = subprocess.run(['exiftool', '-json', '-n', str(path)], capture_output=True,
                             text=True, check=True, timeout=15)
        data = json.loads(run.stdout)[0]
        return {k: data.get(k) for k in ('Make','Model','ISO','FocusDistance',
            'ExposureTime','Flash','FocalLength','LensModel','Extender','DateTimeOriginal')
            if data.get(k) is not None}
    except (FileNotFoundError, subprocess.SubprocessError, ValueError, IndexError, KeyError):
        if Path(path).suffix.lower() == '.raf':
            return {'warning': 'Install exiftool for RAF acquisition metadata'}
        try:
            from PIL import Image, ExifTags
            with Image.open(path) as img:
                tags = {ExifTags.TAGS.get(k, str(k)): str(v) for k,v in img.getexif().items()}
            return tags
        except Exception:
            return {}
