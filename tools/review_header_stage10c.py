"""Isolated GUI checks, native screenshots, and editor transaction checks."""
from pathlib import Path
import sys, json, traceback
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/stage10c/header-2026-10-13/gui-final'
sys.path.insert(0,str(ROOT/'FRELLED 6'))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import header_editor as h, fits_headers as science, runtime, analysis
    viewer.register()
    main=bpy.context.window
    results={};state={'step':0}
    def check(name,value):
        assert value,name
        results[name]=True
    def editor():
        w=next(w for w in bpy.context.window_manager.windows if w.screen.get('frelled_header_window'))
        a=w.screen.areas[0];r=next(r for r in a.regions if r.type=='WINDOW')
        return w,a,r
    def context(w,a,r): return bpy.context.temp_override(window=w,area=a,region=r)
    def tick():
        try:
            a=next(a for a in main.screen.areas if a.type=='VIEW_3D')
            r=next(r for r in a.regions if r.type=='WINDOW')
            s=main.scene;step=state['step']
            if step==0:
                s['frelled_viewer']=True
                runtime.configure_view(a)
                s.frelled.filepath=str(ROOT/'FRELLED_v5.0.2_reference/M33.fits')
                check('M33 axes',analysis.redraw(s))
                runtime.frame_cube(s,(80,270,300))
                with context(main,a,r): bpy.ops.frelled.header_open()
                state['step']=1;return 2
            if step==1:
                w,ea,er=editor()
                with context(w,ea,er):
                    check('native editor panel',h.FRELLED_PT_header_editor.poll(bpy.context))
                    check('native panels filtered',not bpy.types.SCENE_PT_scene.poll(bpy.context))
                    check('navigation bar hidden',next(r for r in ea.regions if r.type=='NAVIGATION_BAR').width<=1)
                    p=h.state(bpy.context)
                    check('all M33 cards listed',len(p.rows)>30)
                    bpy.ops.screen.screenshot(filepath=str(OUT/'editor.png'))
                    p.index=next(i for i,row in enumerate(p.rows) if row.keyword=='BUNIT')
                    state['unit_index']=p.index
                w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=800,y=er.height-135)
                w.event_simulate(type='LEFTMOUSE',value='PRESS',x=800,y=er.height-135)
                w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=800,y=er.height-135)
                w.event_simulate(type='A',value='PRESS',ctrl=True)
                w.event_simulate(type='A',value='RELEASE',ctrl=True)
                for char in 'Native edit':
                    w.event_simulate(type='A',value='PRESS',unicode=char)
                    w.event_simulate(type='A',value='RELEASE')
                w.event_simulate(type='RET',value='PRESS');w.event_simulate(type='RET',value='RELEASE')
                state['step']=2;return 1
            if step==2:
                w,ea,er=editor()
                with context(w,ea,er):
                    p=h.state(bpy.context)
                    check('native click and typing edits a cell',any(row.comment=='Native edit' for row in p.rows))
                    p.rows[state['unit_index']].value="'Jy/beam'"
                    p.rows[state['unit_index']].comment='Corrected for analysis'
                    check('draft not applied',science.current(s.frelled_analysis.filepath) is None)
                    bpy.ops.frelled.header_add()
                    p.rows[-1].keyword='NEWKEY';p.rows[-1].value='42';p.rows[-1].comment='Header editor test'
                    bpy.ops.screen.screenshot(filepath=str(OUT/'edited.png'))
                    check('accept operator',bpy.ops.frelled.header_accept()=={'FINISHED'})
                state['step']=3;return 1
            if step==3:
                check('accept closes editor',len(bpy.context.window_manager.windows)==1)
                check('accepted units',science.current(s.frelled_analysis.filepath) is not None)
                from viewer.coordinates import read_header
                check('M33 corrected BUNIT',read_header(s.frelled_analysis.filepath)[0]['BUNIT']=='Jy/beam')
                check('header changes force axes rebuild',analysis.redraw(s))
                with context(main,a,r):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'coordinate-panel.png'))
                    bpy.ops.frelled.header_open()
                state['step']=4;return 1
            if step==4:
                w,ea,er=editor()
                with context(w,ea,er):
                    check('revert operator',bpy.ops.frelled.header_revert()=={'FINISHED'})
                    check('revert removes accepted',science.current(s.frelled_analysis.filepath) is None)
                    p=h.state(bpy.context)
                    row=next(row for row in p.rows if row.keyword=='NAXIS1');row.value=str(int(row.value)+1)
                    check('protected confirmation opens',bpy.ops.frelled.header_accept('INVOKE_DEFAULT')=={'RUNNING_MODAL'})
                state['step']=5;return 1
            if step==5:
                w,ea,er=editor()
                with context(w,ea,er): bpy.ops.screen.screenshot(filepath=str(OUT/'protected-warning.png'))
                w.event_simulate(type='ESC',value='PRESS')
                w.event_simulate(type='ESC',value='RELEASE')
                state['step']=6;return 1
            if step==6:
                w,ea,er=editor()
                with context(w,ea,er):
                    check('warning cancellation leaves original',science.current(s.frelled_analysis.filepath) is None)
                    bpy.ops.frelled.header_cancel()
                with context(main,a,r): bpy.ops.frelled.header_open()
                state['step']=7;return 1
            if step==7:
                w,ea,er=editor()
                with context(w,ea,er):
                    p=h.state(bpy.context)
                    row=next(row for row in p.rows if row.keyword=='BUNIT');row.value="'K'"
                    bpy.ops.frelled.header_accept()
                with context(main,a,r):
                    check('save dialog opens',bpy.ops.frelled.header_save('INVOKE_DEFAULT')=={'RUNNING_MODAL'})
                state['step']=8;return 1
            if step==8:
                with context(main,a,r): bpy.ops.screen.screenshot(filepath=str(OUT/'save-dialog.png'))
                main.event_simulate(type='ESC',value='PRESS');main.event_simulate(type='ESC',value='RELEASE')
                state['step']=9;return 1
            if step==9:
                with context(main,a,r): bpy.ops.frelled.header_open()
                state['step']=10;return 1
            if step==10:
                w,ea,er=editor()
                with context(w,ea,er): bpy.ops.frelled.header_cancel()
                check('cancel removes accepted',science.current(s.frelled_analysis.filepath) is None)
                check('cancel closes window',len(bpy.context.window_manager.windows)==1)
                viewer.unregister();viewer.register();viewer.unregister()
                check('GUI registration cycle',True)
                (OUT/'checks.json').write_text(json.dumps(results,indent=2))
                with context(main,a,r): bpy.ops.wm.quit_blender()
                return None
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            (OUT/'state.json').write_text(json.dumps(state))
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
            return None
        return .5
    bpy.app.timers.register(tick,first_interval=3)
