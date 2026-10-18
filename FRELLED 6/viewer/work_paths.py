"""Disposable local working paths, shared by Blender and standalone checks."""
import os
from pathlib import Path
from uuid import uuid4


def root():
    value = os.environ.get('FRELLED_WORK_DIR')
    path = Path(value).expanduser() if value else Path(__file__).resolve().parents[3] / 'User Stuff/Testing'
    path = path.resolve()
    installation = Path(__file__).resolve().parents[2]
    if path == installation or path.is_relative_to(installation):
        raise ValueError('The disposable working folder must be outside the FRELLED installation.')
    return path


def directory(name):
    path = root() / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def job(kind):
    path = directory('Jobs') / kind / uuid4().hex
    path.mkdir(parents=True)
    return path
