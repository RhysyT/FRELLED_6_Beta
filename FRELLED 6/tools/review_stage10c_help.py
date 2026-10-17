"""Native help windows, scrolling, reuse, closing and query-help coexistence."""
from pathlib import Path
import sys,json,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10c/help-windows-2026-10-13'
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import panel_help as h,catalogue_help as q,help_window_geometry as g,runtime,analysis
    viewer.register()
    main=bpy.context.window
    state={'step':0,'index':0}; report={}
    pages=list(h.PAGES)
    def check(name,value):
        assert value,name
        report[name]=True
    def target(page):
        w,a=h.help_window(bpy.context,page)
        r=next(r for r in a.regions if r.type=='WINDOW')
        return w,a,r
    def shot(page,filename):
        w,a,r=target(page)
        with bpy.context.temp_override(window=w,area=a,region=r):
            bpy.ops.screen.screenshot(filepath=str(OUT/filename))
    def close(page):
        w,a,r=target(page)
        with bpy.context.temp_override(window=w,area=a,region=r):
            check('close_'+page,bpy.ops.frelled.panel_help_close()=={'FINISHED'})
    def tick():
        try:
            a=next(a for a in main.screen.areas if a.type=='VIEW_3D')
            r=next(r for r in a.regions if r.type=='WINDOW')
            step=state['step']
            if step==0:
                s=main.scene;s['frelled_viewer']=True
                runtime.configure_view(a)
                s.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
                check('axes_ready',analysis.redraw(s))
                with bpy.context.temp_override(window=main,area=a,region=r):
                    bpy.ops.frelled.navigate(action='XY')
                runtime.frame_cube(s,(80,270,300))
                next(r for r in a.regions if r.type=='UI').active_panel_category='FITS Analysis'
                state['step']=1;return 2
            if step==1:
                with bpy.context.temp_override(window=main,area=a,region=r):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'icon-buttons.png'))
                tools=next(r for r in a.regions if r.type=='TOOLS')
                x=tools.x+tools.width-30;y=tools.y+tools.height-343
                main.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
                main.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
                main.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
                state['step']=2;return 1
            if step==2:
                w,area,region=target('navigation')
                check('native_icon_click_opens_help',True)
                check('native_help_window',len(w.screen.areas)==1 and area.type=='PROPERTIES')
                with bpy.context.temp_override(window=w,area=area,region=region):
                    check('native_scene_panels_hidden',not bpy.types.SCENE_PT_scene.poll(bpy.context))
                    check('query_help_not_drawn_here',not q.FRELLED_PT_catalogue_help.poll(bpy.context))
                check('editor_header_hidden',not area.spaces.active.show_region_header)
                check('navigation_bar_hidden',next(r for r in area.regions if r.type=='NAVIGATION_BAR').width<=1)
                shot('navigation','navigation-help.png')
                pointer=w.as_pointer()
                with bpy.context.temp_override(window=main,area=a,region=r):
                    check('reuse_navigation',bpy.ops.frelled.panel_help_open(page='navigation')=={'FINISHED'} and target('navigation')[0].as_pointer()==pointer)
                    q.open_help(bpy.context,'CATALOGUE')
                    h.open_help(bpy.context,'mapping')
                state['step']=3;return 1
            if step==3:
                w,area,region=target('mapping')
                shot('mapping','mapping-top.png')
                state['scroll_start']=region.view2d.region_to_view(0,0)[1]
                for _ in range(60):
                    w.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=region.width//2,y=region.height//2)
                qw,qa=q.help_window(bpy.context,'CATALOGUE')
                qr=next(r for r in qa.regions if r.type=='WINDOW')
                with bpy.context.temp_override(window=qw,area=qa,region=qr):
                    check('query_help_still_visible',q.FRELLED_PT_catalogue_help.poll(bpy.context))
                    check('new_help_not_in_query',not h.FRELLED_PT_panel_help.poll(bpy.context))
                    check('query_scene_panels_hidden',not bpy.types.SCENE_PT_scene.poll(bpy.context))
                state['step']=4;return 3
            if step==4:
                w,area,region=target('mapping')
                check('native_vertical_scrolling',abs(region.view2d.region_to_view(0,0)[1]-state['scroll_start'])>100)
                shot('mapping','mapping-bottom.png')
                handle=h._native_handles[w.as_pointer()]
                check('help_title',g.title(handle)==h.window_title('mapping'))
                monitor,rect=g.dimensions(handle)
                check('matching_query_window_size',rect.right-rect.left==(monitor.monitor.right-monitor.monitor.left)//3 and rect.bottom-rect.top==(monitor.monitor.bottom-monitor.monitor.top)//2)
                with bpy.context.temp_override(window=main,area=a,region=r): h.open_help(bpy.context,'mapping')
                state['step']=5;return .7
            if step==5:
                w,area,region=target('mapping')
                state['scroll_reopened']=region.view2d.region_to_view(0,0)[1]
                shot('mapping','mapping-reopened.png')
                check('reopen_scrolls_to_top',abs(region.view2d.region_to_view(0,0)[1]-state['scroll_start'])<5)
                close('mapping');close('navigation')
                qw,qa=q.help_window(bpy.context,'CATALOGUE');qr=next(r for r in qa.regions if r.type=='WINDOW')
                with bpy.context.temp_override(window=qw,area=qa,region=qr):
                    check('query_close_unchanged',bpy.ops.frelled.catalogue_help_close()=={'FINISHED'})
                state['step']=6;return .5
            if step==6:
                if state['index']==len(pages):
                    check('all_windows_closed',len(bpy.context.window_manager.windows)==1)
                    check('help_handles_cleaned',not h._native_handles)
                    viewer.unregister();viewer.register();viewer.unregister()
                    check('registration_cycle',True)
                    (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
                    with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
                    return None
                page=pages[state['index']]
                with bpy.context.temp_override(window=main,area=a,region=r):
                    check('open_'+page,bpy.ops.frelled.panel_help_open(page=page)=={'FINISHED'})
                state['step']=7;return .7
            if step==7:
                page=pages[state['index']];w,area,region=target(page)
                with bpy.context.temp_override(window=w,area=area,region=region):
                    check('page_'+page,h.FRELLED_PT_panel_help.poll(bpy.context) and not bpy.types.SCENE_PT_scene.poll(bpy.context))
                close(page)
                state['index']+=1;state['step']=6;return .3
        except Exception:
            (OUT/'gui-failure.txt').write_text(traceback.format_exc())
            (OUT/'gui-state.json').write_text(json.dumps(state,indent=2))
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
        return .5
    bpy.app.timers.register(tick,first_interval=3)
