"""Bounded profile/workspace tests. All mutations belong to a new beta job."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile

REPO = Path(__file__).resolve().parents[1]


def main():
    spec = importlib.util.spec_from_file_location('launch_profile', REPO / 'FRELLED 6/launch_profile.py')
    profile = importlib.util.module_from_spec(spec); spec.loader.exec_module(profile)
    parent = REPO.parent / 'Beta Release Testing/Stage3G/Jobs'
    parent.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='unit-', dir=parent)).resolve()
    launch = profile.profile_directory(job / 'Profile')
    checks = {}

    def check(name, value):
        assert value, name
        checks[name] = True

    def refuses(name, function):
        try:
            function()
        except (ValueError, OSError):
            check(name, True)
        else:
            raise AssertionError(name)

    check('fresh profile requires choice', profile.configured_workspace(launch) is None)
    poison = dict(os.environ, BLENDER_USER_CONFIG='old-normal', FRELLED_WORK_DIR='old-work',
                  FRELLED_IMAGE_REPOSITORY='old-assets', PYTHONPATH='old-site', QT_PLUGIN_PATH='old-plugin')
    env = profile.environment(launch, poison)
    check('old work/assets not inherited before choice', 'FRELLED_WORK_DIR' not in env and 'FRELLED_IMAGE_REPOSITORY' not in env)
    check('old Python/Qt paths removed', 'PYTHONPATH' not in env and 'QT_PLUGIN_PATH' not in env)
    check('resource/config/cache/temp roots isolated', all(profile.canonical(env[k]).is_relative_to(launch) for k in (
        'BLENDER_USER_CONFIG','BLENDER_USER_SCRIPTS','BLENDER_USER_DATAFILES','BLENDER_USER_EXTENSIONS',
        'MPLCONFIGDIR','ASTROPY_CONFIG_DIR','ASTROPY_CACHE_DIR','TMP','TEMP','XDG_CONFIG_HOME','LOCALAPPDATA')))
    check('resource folders already exist', all(profile.canonical(env[k]).is_dir() for k in (
        'BLENDER_USER_CONFIG','BLENDER_USER_SCRIPTS','BLENDER_USER_DATAFILES','BLENDER_USER_EXTENSIONS')))
    if os.name == 'nt':
        check('Windows extension root uses extended addressing', env['BLENDER_USER_EXTENSIONS'].startswith('\\\\?\\'))
    refuses('profile cannot be source', lambda: profile.profile_directory(REPO / 'bad-profile'))
    refuses('workspace cannot be source', lambda: profile.choose_workspace(launch, REPO / 'bad-work'))
    refuses('workspace cannot overlap profile', lambda: profile.choose_workspace(launch, launch))
    refuses('blank choice refused', lambda: profile.choose_workspace(launch, ''))
    conflict = job / 'Conflict'; conflict.mkdir(); (conflict / 'Work').write_text('user-owned')
    refuses('conflicting file preserved', lambda: profile.choose_workspace(launch, conflict))
    check('conflict file contents unchanged', (conflict / 'Work').read_text() == 'user-owned')
    check('refusals do not persist choice', profile.configured_workspace(launch) is None)
    chosen = job / "Working folder's 50% & sky \u03b1"
    chosen.mkdir()
    retained = chosen / 'keep.txt'; retained.write_text('existing data')
    paths = profile.choose_workspace(launch, chosen)
    check('agreed layout created', all(p.is_dir() for p in paths.values()))
    check('existing files preserved', retained.read_text() == 'existing data')
    check('choice survives independent reload', profile.configured_workspace(launch) == paths)
    profile.apply_workspace(env, paths)
    check('work and durable assets have separate roots', Path(env['FRELLED_WORK_DIR']) == paths['work'] and Path(env['FRELLED_IMAGE_REPOSITORY']) == paths['images'])
    explicit = job / 'Explicit central repository'; explicit.mkdir()
    profile.atomic_json(Path(env['FRELLED_MANAGEMENT_SETTINGS']), dict(repository=str(explicit)))
    profile.apply_workspace(env, paths)
    check('explicit Project management repository persists', Path(env['FRELLED_IMAGE_REPOSITORY']) == explicit)
    profile.atomic_json(launch / 'workspace.json', dict(schema=1, workspace=str(job / 'Unavailable')))
    refuses('missing configured workspace requires new choice', lambda: profile.configured_workspace(launch))
    check('missing workspace not silently recreated', not (job / 'Unavailable').exists())
    (launch / 'workspace.json').write_text('{broken')
    refuses('corrupt settings require new choice', lambda: profile.configured_workspace(launch))
    (job / 'checks.json').write_text(json.dumps(dict(passed=True, checks=checks, job=str(job)), indent=2)+'\n')
    print(json.dumps(dict(passed=len(checks), job=str(job)), indent=2))


if __name__ == '__main__':
    main()
