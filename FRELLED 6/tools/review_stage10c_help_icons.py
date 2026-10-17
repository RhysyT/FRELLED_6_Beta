"""Visual inspection of help buttons inside expanded panel bodies."""
from pathlib import Path
import sys,json,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10c/help-icons-2026-10-13'
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import runtime,analysis
    viewer.register()
    main=bpy.context.window
    state={'step':0}; report={}
    def click(region,xoffset,from_top):
        x=region.x+xoffset;y=region.y+region.height-from_top
        main.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
        main.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
        main.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
    def tick():
        try:
            area=next(a for a in main.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            left=next(r for r in area.regions if r.type=='UI')
            right=next(r for r in area.regions if r.type=='TOOLS')
            step=state['step']
            if step==0:
                s=main.scene;s['frelled_viewer']=True
                runtime.configure_view(area)
                s.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
                assert analysis.redraw(s)
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.frelled.navigate(action='XY')
                runtime.frame_cube(s,(80,270,300))
                left.active_panel_category='FITS Display'
                panels=[getattr(bpy.types,'FRELLED_PT_'+key) for key in viewer.panel_help.PAGES]
                assert all(not cls.__dict__.get('draw_header_preset') for cls in panels)
                report['all_fifteen_panels_without_header_help']=True
                state['step']=1;return 2
            if step==1:
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'display-collapsed.png'))
                click(left,130,628)
                state['step']=2;return 1
            if step==2:
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'display-expanded.png'))
                click(left,130,628)
                click(right,40,18)
                state['step']=3;return 1
            if step==3:
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'coordinates-collapsed.png'))
                click(right,40,50)
                left.active_panel_category='FITS Analysis'
                state['step']=4;return 1
            if step==4:
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-collapsed.png'))
                x=left.x+left.width//2;y=left.y+left.height//2
                for _ in range(10): main.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=x,y=y)
                state['step']=5;return 1
            if step==5:
                with bpy.context.temp_override(window=main,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-lower.png'))
                viewer.unregister();viewer.register();viewer.unregister()
                report['registration_cycle']=True
                (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
                with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
                return None
        except Exception:
            (OUT/'gui-failure.txt').write_text(traceback.format_exc())
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
        return .5
    bpy.app.timers.register(tick,first_interval=3)
