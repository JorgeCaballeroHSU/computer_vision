"""Validated per-dataset preprocessing settings, without changing the SQLite schema.

The JSON sidecar is created next to the database and cannot be modified after
any derived artifacts exist for its dataset. Historical files remain unchanged.
"""
import json
import math
import os
import tempfile
from pathlib import Path

DEFAULTS = {'tileSize': 512, 'tileStride': 206, 'padding': 'VALID',
            'baseSeed': 42, 'brightness': 0.1, 'contrast': 0.5,
            'saturation': 0.25, 'hue': 0.1}

def validate(values):
    """Validate supported settings; tile size is fixed by current CNN inputs."""
    if not isinstance(values, dict) or set(values) != set(DEFAULTS):
        raise ValueError('Expected all preprocessing fields, without extras')
    data = dict(values)
    if type(data['tileSize']) is not int or data['tileSize'] != 512:
        raise ValueError('Tile size must remain 512 for existing CNN architectures')
    if type(data['tileStride']) is not int or not 1 <= data['tileStride'] <= 512:
        raise ValueError('Stride must be an integer between 1 and 512')
    if data['padding'] != 'VALID':
        raise ValueError('Only VALID padding is supported')
    if type(data['baseSeed']) is not int or not 0 <= data['baseSeed'] <= 2**31-1:
        raise ValueError('Invalid base seed')
    for name, limit in [('brightness', 1), ('contrast', 1), ('saturation', 1), ('hue', .5)]:
        v = data[name]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= limit or (name in ('contrast', 'saturation') and v == 1):
            raise ValueError('Invalid ' + name)
        data[name] = float(v)
    return data

def path(db_file, dataset_id):
    """Place settings alongside the database, keyed by the database-generated ID."""
    return Path(db_file).resolve().parent / f'preprocessing_dataset_{int(dataset_id)}.json'

def load(db_file, dataset_id):
    """Read saved configuration or return the established defaults."""
    target = path(db_file, dataset_id)
    return validate(json.loads(target.read_text())) if target.exists() else dict(DEFAULTS)

def save(db_file, dataset_id, values):
    """Atomically save settings; the route must check for existing artifacts."""
    values = validate(values)
    target = path(db_file, dataset_id)
    fd, tmp = tempfile.mkstemp(prefix='.processing_', dir=target.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(values, stream, indent=2, sort_keys=True)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return values
