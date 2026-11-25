"""Configure only the release profile's local extension repository."""
import json
import os
from pathlib import Path
import sys
import bpy

profile = Path(os.environ['FRELLED_SETUP_PROFILE']).resolve()
def canonical(value):
    text = os.path.realpath(value)
    return Path(text[4:] if text.startswith('\\\\?\\') else text)
assert canonical(bpy.utils.user_resource('CONFIG')) == profile / 'resources/config'
bpy.context.preferences.use_preferences_save = False
repos = bpy.context.preferences.extensions.repos
folder = profile / 'resources/extensions/frelled_local'
if sys.argv[-1] == 'removed':
    assert not any((folder / name).exists() for name in ('frelled', 'frelled_dev_dependencies')), 'FRELLED code was not removed'
    from importlib.metadata import distributions
    version = f'python{sys.version_info.major}.{sys.version_info.minor}'
    managed = canonical(bpy.utils.user_resource('EXTENSIONS')) / '.local/lib' / version / 'site-packages'
    assert not list(distributions(path=[str(managed)])), 'Managed dependencies remain after removal'
else:
    matches = [repo for repo in repos if repo.module == 'frelled_local']
    assert len(matches) <= 1, 'Duplicate FRELLED repository'
    if matches:
        repo = matches[0]
        assert not repo.use_remote_url, 'Unexpected remote repository'
        if canonical(repo.directory) != folder:
            previous = canonical(os.environ['FRELLED_SETUP_PREVIOUS_PROFILE'])
            assert previous != profile and canonical(repo.directory) == previous / 'resources/extensions/frelled_local', 'FRELLED repository points outside its recorded profile'
            # Explicit reinstall in a moved owned profile repairs only our entry.
            folder.mkdir(parents=True, exist_ok=True)
            repo.custom_directory = str(folder)
            repo.use_custom_directory = True
            bpy.ops.wm.save_userpref()
    else:
        folder.mkdir(parents=True, exist_ok=True)
        repo = repos.new(name='FRELLED local', module='frelled_local', custom_directory=str(folder))
        repo.use_custom_directory = True
        repo.use_remote_url = False
        bpy.ops.wm.save_userpref()
