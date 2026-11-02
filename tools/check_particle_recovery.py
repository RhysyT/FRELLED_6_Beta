"""Recovery from invalid appearance columns without rereading valid sources."""
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, particle_jobs as jobs

OUT = work_paths.directory('particle-recovery')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def no_read(*args, **kwargs):
    raise AssertionError('Appearance edits must not reread the source')


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
text = OUT / 'negative.txt'
text.write_text('# x y z MagB\n100 200 300 -20\n110 210 310 -18\n')
table = OUT / 'negative.fits'
fits.BinTableHDU.from_columns([
    fits.Column(name=name, format='D', array=data) for name, data in zip(
        ['x', 'y', 'z', 'MagB'], [[100, 110], [200, 210], [300, 310], [-20, -18]])
]).writeto(table, overwrite=True)
bpy.ops.frelled.particle_add()
c = particles.active(scene)


def recover(label):
    entry = rt.entries[rt.key(c)]
    source = entry['source']
    check(label + ': valid source retained despite invalid radius',
          c.loaded and c.particle_count == 0 and 'radii must be non-negative' in c.status
          and entry['renderer'] is None and 'bounds' not in entry)
    reader = rt.particle_io.Source
    rt.particle_io.Source = no_read
    try:
        c.size_source = 'CUSTOM'
        check(label + ': Custom immediately recovers without a read',
              c.particle_count == 2 and c.loaded and not c.status and entry['source'] is source
              and np.all(entry['data'][:, 3] == c.size))
        check(label + ': recovery frames source and applies timeline',
              not entry.get('frame_on_recovery') and scene.frame_start == source.start
              and scene.frame_end == source.end)
        for mode in ('SPH', 'NBODY'):
            c.mode = mode
            c.size_source = 'COLUMN_4'
            check(label + ': ' + mode + ' invalid selection hides particles',
                  c.particle_count == 0 and entry['renderer'] is None and 'bounds' not in entry)
            c.size_source = 'CUSTOM'
            check(label + ': ' + mode + ' Custom recovers again',
                  c.particle_count == 2 and not c.status and entry['source'] is source)
        c.size = .5
        check(label + ': subsequent size edits update packed radii', np.all(entry['data'][:, 3] == .5))
    finally:
        rt.particle_io.Source = reader


rt.busy = True
c.filepath = str(text)
rt.busy = False
check('Initial synchronous invalid display reports failure', not rt.load(c, reset_columns=True))
recover('Text direct load')
rt.busy = True
c.filepath = str(table)
rt.busy = False
check('Worker starts for FITS table', jobs.start(c, reset_columns=True, frame=True))
deadline = time.monotonic() + 30
while jobs.active:
    assert time.monotonic() < deadline, 'Worker timeout'
    jobs.poll()
    time.sleep(.02)
recover('FITS worker load')
rt.busy = True
c.filepath = str(OUT / 'missing.txt')
rt.busy = False
check('Missing source is rejected', not rt.load(c, reset_columns=True))
check('Read errors still discard previous source and geometry', not c.loaded and rt.key(c) not in rt.entries)
rt.busy = True
c.filepath = str(table)
rt.busy = False
check('Invalid display can be installed again', not rt.load(c, reset_columns=True))
bpy.ops.frelled.particle_remove()
check('Removing invalid component releases retained data', not rt.entries)


def report(error=None):
    (OUT / ('viewport.json' if not bpy.app.background else 'checks.json')).write_text(
        json.dumps(dict(checks=checks, error=error), indent=2), encoding='utf-8')
    print(f'{len(checks)} particle recovery checks; error={error}', flush=True)


if bpy.app.background:
    viewer.unregister()
    report()
else:
    bpy.ops.frelled.particle_add()
    c = particles.active(scene)
    rt.busy = True
    c.filepath = str(table)
    rt.busy = False
    assert not rt.load(c, reset_columns=True)
    state = dict(step=0)

    def tick():
        try:
            area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
            space = area.spaces.active
            if state['step'] == 0:
                c.size_source = 'CUSTOM'
                check('Viewport automatically centres on recovered particles',
                      np.allclose(space.region_3d.view_location, [105, 305, 205]))
                space.overlay.show_overlays = False
                area.tag_redraw()
            else:
                entry = rt.entries[rt.key(c)]
                check('Viewport builds GPU textures after recovery', c.particle_count == 2 and not c.status
                      and entry['renderer'].shader is not None and not entry['renderer'].dirty)
                bpy.ops.screen.screenshot(filepath=str(OUT / 'recovered.png'))
                report()
                bpy.ops.wm.quit_blender()
                return None
            state['step'] += 1
            return 1.
        except Exception:
            report(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=1.)
