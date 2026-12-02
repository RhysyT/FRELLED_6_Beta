"""Focused source-viewer Help check in an isolated native Blender window."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def controller():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', required=True)
    args = parser.parse_args()
    assert args.job.isalnum() and len(args.job) <= 4
    testing = ROOT.parent / 'Beta Release Testing'
    os.environ['FRELLED_WORK_DIR'] = str(testing / 'H1')
    paths = load('help_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    out = paths.directory(args.job)
    assert not list(out.iterdir()), 'Preserve the previous check'
    assert len(str(out / 'open-confirmation.png')) < 240
    profile = load('help_profile', ROOT / 'FRELLED 6/launch_profile.py')
    support = load('help_preservation', ROOT / 'tools/stage3c_runner.py')
    template = ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend'
    protected = support.normal_preferences() + [template]
    before = support.snapshot(protected)
    env = profile.environment(out / 'p')
    env['FRELLED_WORK_DIR'] = str(out / 'Work')
    env['FRELLED_IMAGE_REPOSITORY'] = str(out / 'Images')
    prep = ('import bpy,os; from pathlib import Path; '
            'assert Path(bpy.utils.user_resource("CONFIG")).resolve()==Path(os.environ["BLENDER_USER_CONFIG"]).resolve(); '
            'bpy.context.preferences.use_preferences_save=False')
    with (out / 'blender.log').open('w', encoding='utf-8') as log:
        prepared = subprocess.run([str(ROOT.parent / 'blender-5.2.1-windows-x64/blender.exe'),
            '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
            '--python-expr', prep+'; bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()'],
            env=env, stdout=log, stderr=subprocess.STDOUT, timeout=60)
        assert prepared.returncode == 0, 'Isolated preference preparation failed'
        result = subprocess.run([str(ROOT.parent / 'blender-5.2.1-windows-x64/blender.exe'),
            '--enable-autoexec', '--enable-event-simulate',
            '--window-geometry', '40', '40', '1400', '1000', '--python-exit-code', '1',
            '--python-expr', prep, str(template), '--python', str(Path(__file__).resolve()),
            '--', '--native', str(out)], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
    assert result.returncode == 0, 'See ' + str(out / 'blender.log')
    record = json.loads((out / 'native.json').read_text())
    record['protected_files'] = len(before)
    record['protected_unchanged'] = support.snapshot(protected) == before
    record['passed'] = record['passed'] and record['protected_unchanged']
    (out / 'result.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    assert record['passed'], record
    print(json.dumps(dict(passed=True, checks=len(record['checks']), protected=len(before), output=str(out))))


def native():
    import bpy
    import importlib
    import traceback
    from types import SimpleNamespace, ModuleType
    from unittest.mock import patch
    import viewer
    from viewer import help_menu as menu
    out = Path(sys.argv[-1])
    checks = []

    def check(name, value):
        assert value, name
        checks.append(name)

    class Layout:
        def __init__(self):
            self.items = []
            self.labels = []
        def label(self, *, text):
            self.labels.append(text)
        def operator(self, name, **kwargs):
            self.items.append(name)
        def separator(self):
            pass

    def draw(module):
        layout = Layout()
        module.draw_help(SimpleNamespace(layout=layout), bpy.context)
        return layout

    def steps():
        yield 1.0
        check('source viewer and Help hook registered', viewer._registered and menu._registered)
        check('source menu order and standard Blender group', draw(menu).items == [c.bl_idname for c in menu.CLASSES]
              and draw(menu).labels == ['FRELLED', 'Blender'])
        check('source uses generated offline manual', menu.manual_url() == (ROOT / 'FRELLED 6/docs/HTML_manual/index.html').as_uri())
        with patch.object(menu.runtime_locations, 'resource', return_value=out / 'absent.html'):
            check('missing source manual uses online fallback', menu.manual_url() == menu.MANUAL_URL)
        expected = ['Access the complete FRELLED menu.',
            'Report possible bugs and request new features here. General venting also accepted.',
            'Open the FRELLED layout for exploring astronomical FITS cubes (useful in invoking FRELLED in standard Blender windows).']
        check('native source operator tooltips match requested text', [getattr(bpy.ops.frelled, c.bl_idname.split('.')[1]).get_rna_type().description
              for c in menu.CLASSES] == expected)
        urls = []
        proxy = SimpleNamespace(ops=SimpleNamespace(wm=SimpleNamespace(url_open=lambda **kw: urls.append(kw['url']) or {'FINISHED'})))
        with patch.object(menu, 'bpy', proxy):
            menu.FRELLED_OT_source_manual.execute(None, None)
            menu.FRELLED_OT_source_issue.execute(None, None)
        check('source manual and issue actions route correctly', urls == [menu.manual_url(), menu.ISSUES_URL])
        scene = bpy.context.scene
        scene['help_menu_check'] = 'retained'
        bpy.ops.frelled.source_interface()
        yield .4
        check('opening interface in FRELLED retains the scene', bpy.context.scene == scene and scene['help_menu_check'] == 'retained')
        bpy.ops.wm.call_menu(name='TOPBAR_MT_help')
        yield .4
        bpy.ops.screen.screenshot(filepath=str(out / 'help-menu.png'))
        bpy.context.window.event_simulate(type='ESC', value='PRESS')
        bpy.context.window.event_simulate(type='ESC', value='RELEASE')
        yield .3
        ordinary = bpy.data.scenes.new('Standard Blender scene')
        ordinary['help_menu_unsaved'] = 'retained'
        bpy.context.window.scene = ordinary
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        with bpy.context.temp_override(window=window, area=area,
                region=next(r for r in area.regions if r.type == 'WINDOW')):
            bpy.ops.mesh.primitive_cube_add()
            bpy.ops.ed.undo_push(message='Unsaved Help menu fixture')
        check('standard scene fixture is unsaved', bpy.data.is_dirty)
        calls = []
        def open_mainfile(*args, **kwargs):
            result = bpy.ops.wm.open_mainfile(*args, **kwargs)
            calls.append((args, kwargs, result))
            return result
        proxy_open = SimpleNamespace(context=bpy.context, app=bpy.app,
            ops=SimpleNamespace(wm=SimpleNamespace(open_mainfile=open_mainfile)))
        with patch.object(menu, 'bpy', proxy_open):
            bpy.ops.frelled.source_interface()
            yield .5
        check('standard scene opening requests native unsaved-work confirmation', len(calls) == 1 and
              calls[0][0] == ('INVOKE_DEFAULT',) and calls[0][2] in ({'RUNNING_MODAL'}, {'INTERFACE'}))
        check('source interface uses this checkout template', calls[0][1]['filepath'] == str(ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend'))
        check('source opening bypasses file chooser and enables trusted startup',
              calls[0][1]['display_file_selector'] is False and calls[0][1]['use_scripts'] is True)
        bpy.ops.screen.screenshot(filepath=str(out / 'open-confirmation.png'))
        bpy.context.window.event_simulate(type='ESC', value='PRESS')
        bpy.context.window.event_simulate(type='ESC', value='RELEASE')
        yield .3
        check('cancelling interface opening preserves standard scene work', bpy.context.scene == ordinary and ordinary['help_menu_unsaved'] == 'retained')
        bpy.context.window.scene = scene
        for _ in range(2):
            menu.unregister()
            check('source Help unregister removes its operators', not any(c.is_registered for c in menu.CLASSES))
            menu.register()
            check('source Help re-registers once', list(bpy.types.TOPBAR_MT_help.draw._draw_funcs).count(menu.draw_help) == 1)
        menu.unregister()
        with patch.object(menu, '__package__', 'bl_ext.user_default.frelled.viewer'):
            menu.register()
            check('installed viewer does not add a duplicate source menu', not menu._registered)
        menu.register()
        package = ModuleType('_help_extension_probe')
        package.__path__ = [str(ROOT / 'FRELLED 6')]
        sys.modules[package.__name__] = package
        entry = importlib.import_module(package.__name__ + '.extension_entry')
        classes = (entry.FRELLED_OT_open_manual, entry.FRELLED_OT_report_issue, entry.FRELLED_OT_open_interface)
        for cls in classes:
            bpy.utils.register_class(cls)
        try:
            check('local extension menu order matches source', draw(entry).items == [c.bl_idname for c in classes])
            check('local extension tooltips match source', [getattr(bpy.ops.frelled, c.bl_idname.split('.')[1]).get_rna_type().description
                  for c in classes] == expected)
            urls.clear()
            with patch.object(entry, 'bpy', proxy):
                entry.FRELLED_OT_open_manual.execute(None, None)
                entry.FRELLED_OT_report_issue.execute(None, None)
            check('local extension actions retain FRELLED URLs', urls == [entry.manual_url(), entry.ISSUES_URL])
        finally:
            for cls in reversed(classes):
                bpy.utils.unregister_class(cls)

    iterator = steps()
    def advance():
        error = None
        try:
            return next(iterator)
        except StopIteration:
            pass
        except Exception:
            error = traceback.format_exc()
        (out / 'native.json').write_text(json.dumps(dict(passed=error is None, checks=checks, error=error), indent=2)+'\n', encoding='utf-8')
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.2)
        return None
    bpy.app.timers.register(advance, first_interval=.5, persistent=True)
    def watchdog():
        if not (out / 'native.json').exists():
            (out / 'native.json').write_text(json.dumps(dict(passed=False,checks=checks,error='Native check timeout')),encoding='utf-8')
            bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(watchdog,first_interval=20,persistent=True)


if __name__ == '__main__':
    native() if '--native' in sys.argv else controller()
