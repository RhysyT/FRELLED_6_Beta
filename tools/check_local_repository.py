"""Read-only checks for the relocated Phase 2 template. Run inside Blender.

Open the copied template with --disable-autoexec and run this script explicitly.
Only docs/REPOSITORY_CHECK.json is written. Neither blend nor preferences is saved.
"""
import ast
import hashlib
import importlib
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
VIEWER_ROOT = ROOT / 'FRELLED 6'
checks = []

assert Path(bpy.data.filepath).resolve() == VIEWER_ROOT / 'FRELLED_v6.0.0_dev.blend'
bpy.context.preferences.use_preferences_save = False
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == ROOT / 'work/repository-check/config'
checks.append('Copied template opened with isolated preferences')

# Run the exact bootstrap stored in the template, as a trusted launcher would.
bootstrap = bpy.data.texts.get('FRELLED_startup.py')
assert bootstrap is not None
assert bootstrap.as_string().strip() == (VIEWER_ROOT / 'viewer/startup.py').read_text(encoding='utf-8').strip()
exec(compile(bootstrap.as_string(), '<copied template bootstrap>', 'exec'))
import viewer
assert viewer._registered
assert Path(viewer.__file__).resolve() == VIEWER_ROOT / 'viewer/__init__.py'
assert Path(bpy.context.scene['frelled_code_root']).resolve() == VIEWER_ROOT
assert all(Path(module.__file__).resolve().is_relative_to(VIEWER_ROOT)
           for name, module in sys.modules.items()
           if name.startswith('viewer.') and getattr(module, '__file__', None))
checks.append('Embedded startup registers relocated source with no original-source fallback')

assert not bpy.context.scene.frelled.filepath
assert not bpy.context.scene.frelled_analysis.filepath
assert not bpy.context.scene.frelled_project.directory
assert not bpy.context.scene.objects
checks.append('Template has no FITS input, project output path or generated scene objects')

from viewer import catalogue_help, panel_help, jobs, surveys
pages = [entry[1] for entry in catalogue_help.PAGES.values()]
pages.extend(entry[1] for entry in panel_help.PAGES.values())
assert catalogue_help.HELP_ROOT == VIEWER_ROOT / 'docs/help'
assert all((catalogue_help.HELP_ROOT / name).is_file() for name in pages)
assert jobs.CACHE_ROOT.is_relative_to(VIEWER_ROOT)
assert surveys.ROOT == VIEWER_ROOT
checks.append(f'All {len(pages)} help routes and runtime output roots resolve inside checkout')

versions = {}
for name in ('numpy', 'astropy', 'scipy', 'skimage', 'spectral_cube', 'PIL', 'matplotlib', 'parmap'):
    module = importlib.import_module(name)
    versions[name] = getattr(module, '__version__', 'not exposed')
checks.append('Scientific dependencies import from external Blender installation')

source_files = list((VIEWER_ROOT / 'viewer').glob('*.py'))
for path in source_files:
    ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
checks.append(f'All {len(source_files)} modern viewer modules parse')

snapshot = json.loads((ROOT / 'docs/REPOSITORY_SNAPSHOT.json').read_text(encoding='utf-8'))
changed = {'AGENTS.md', 'docs/CURRENT.md', 'docs/BLENDER_WORKFLOW.md',
           'docs/EVIDENCE_INDEX.md', 'FRELLED 6/Open_FRELLED_v6.0.0_dev.cmd'}
for item in snapshot['files']:
    path = ROOT / item['path']
    assert path.is_file(), item['path']
    if item['path'] not in changed:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']
checks.append(f"All {len(snapshot['files'])} copied files present; only five planned text files differ")

report = dict(date='2026-10-17', success=True, blender=bpy.app.version_string,
              checks=checks, dependency_versions=versions,
              limitation='Background relocation check. No new GUI, scientific-parity or performance suite.')
(ROOT / 'docs/REPOSITORY_CHECK.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('REPOSITORY_CHECK_OK: '+str(len(checks))+' checks')
