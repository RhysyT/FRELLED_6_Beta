"""Shared paths for maintained checks. Run them through run_regressions.py."""
import importlib.util
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('_regression_work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
work_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work_paths)


def work(relative):
    """Rebase historical work paths into this run, retaining dependency layout."""
    run = Path(os.environ['FRELLED_REGRESSION_RUN']).resolve()
    if not run.is_relative_to(work_paths.root()):
        raise ValueError('Regression outputs must be inside the disposable Testing root')
    path = (run/'legacy'/relative).resolve()
    if not path.is_relative_to(run/'legacy'):
        raise ValueError('Output escaped the regression run')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def input_fits(name):
    directory = Path(os.environ.get('FRELLED_TEST_DATA', REPO.parent/'User Stuff/FITS Files'))
    path = directory/Path(name).name
    if not path.is_file():
        raise FileNotFoundError(f'Required read-only FITS input: {path}')
    return path.resolve()


def python_executable():
    """Use the runner's scientific interpreter, including inside Blender."""
    return Path(os.environ['FRELLED_TEST_PYTHON'])


def save_project(**kwargs):
    from viewer.saving import save_project as save
    return save(**kwargs)


def setup_project():
    """Old scientific checks predate the explicit first-write project choice."""
    import bpy
    from viewer import project_folder
    name = os.environ['FRELLED_REGRESSION_CHECK']
    project_folder.set_directory(bpy.context.scene, str(work('projects/'+name)), adopt=False)


def isolated_job(name):
    """The outer suite run is already unique, so avoid another long UUID path."""
    if os.environ.get('FRELLED_REGRESSION_RUN'):
        return work_paths.directory(name)
    return work_paths.job(name)
