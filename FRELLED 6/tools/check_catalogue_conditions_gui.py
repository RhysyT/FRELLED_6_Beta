"""Capture the revised Conditions popup with isolated Blender preferences."""
from pathlib import Path
import json, sys, traceback

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/advanced-catalogues/conditions-refinement-5'
FIXTURE=ROOT/'work/viewer-checks/advanced-catalogues/conditions-refinement-4'
OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q
original_execute=q.FRELLED_OT_catalogue_dialog.execute
confirmations=0
def confirmed(self,context):
    global confirmations
    confirmations+=1
    return original_execute(self,context)
q.FRELLED_OT_catalogue_dialog.execute=confirmed

viewer.register()
scene=bpy.context.scene; scene['frelled_viewer']=True
p=scene.frelled_catalogues; p.tab='CONDITIONS'
for name,unit,ucd,description in [
    ('Vhel','km/s','spect.dopplerVeloc','Heliocentric optical velocity'),
    ('Bmag','mag','phot.mag','B-band apparent magnitude'),
    ('Name','','meta.id','Catalogue object name')]:
    col=p.columns.add(); col.name=name; col.unit=unit; col.ucd=ucd; col.description=description
p.status=q.QUERY_PROGRESS

# Capture an empty builder and a populated one without querying a provider.
state=0
def step():
    global state
    try:
        area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        if state in (0,3):
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            state+=1; return .8
        if state in (1,4):
            bpy.ops.screen.screenshot(filepath=str(OUT/('empty.png' if state==1 else 'nested.png')))
            if state==4:
                window=bpy.context.window
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=700,y=400)
                for _ in range(12): window.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=700,y=400)
                state=5; return .7
            bpy.context.window.event_simulate(type='ESC',value='PRESS')
            bpy.context.window.event_simulate(type='ESC',value='RELEASE')
            state=2; return .5
        if state==2:
            p.status='Conditions builder visual check.'
            first=q.add_rule(p,column='Vhel',op='BETWEEN',value='1000.00'); first.upper='2000.00'; first.stage='PRE'
            group=q.add_rule(p,'GROUP'); group.logic='ANY'
            child=q.add_rule(p,column='Name',op='EQ',value='NGC 1',parent=group.id)
            nested=q.add_rule(p,'GROUP',parent=group.id)
            nested.logic='NONE'
            q.add_rule(p,column='Bmag',op='LE',value='15',parent=nested.id)
            p.suppress_nearby=True
            state=3; return .3
        if state==5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'nested_scrolled.png'))
            bpy.context.window.event_simulate(type='RET',value='PRESS')
            bpy.context.window.event_simulate(type='RET',value='RELEASE')
            state=50; return .5
        if state in (50,52,54):
            if state==50:
                p.rules.clear()
                q.add_rule(p,column='Vhel',op='EQ',value='1500')
                q.add_rule(p,'GROUP')
                p.suppress_nearby=False
            elif state==52: p.rules[0].op='KNOWN'
            else: p.expert=True
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            state+=1; return .8
        if state in (51,53,55):
            bpy.ops.screen.screenshot(filepath=str(OUT/{51:'single.png',53:'known.png',55:'expert.png'}[state]))
            bpy.context.window.event_simulate(type='ESC',value='PRESS')
            bpy.context.window.event_simulate(type='ESC',value='RELEASE')
            state=6 if state==55 else state+1
            return .5
        if state==6:
            assert confirmations==1
            p.expert=False
            p.tab='CATALOGUE'; p.show_columns=True; p.show_mapping=True
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            state=7; return .8
        if state==7:
            bpy.ops.screen.screenshot(filepath=str(OUT/'catalogue.png'))
            bpy.context.window.event_simulate(type='RET',value='PRESS')
            bpy.context.window.event_simulate(type='RET',value='RELEASE')
            state=8; return .5
        if state==8:
            assert confirmations==2
            path=max(FIXTURE.glob('download-*/result-0/manifest.json'),key=lambda path:path.stat().st_mtime_ns)
            manifest=q.read_json(path)
            folder=OUT/'gui-result'; folder.mkdir(exist_ok=True)
            table=q.science.load_table(path.with_name('table.vot'))
            table=table[np.arange(32)%len(table)]
            table['name']=['NGC '+str(i+1) for i in range(len(table))]
            table['velocity']=np.arange(len(table))*10.+1000.
            q.science.save_table(table,folder/'table.vot')
            path=folder/'manifest.json'; manifest.update(id='gui-result',count=len(table))
            q.science.write_json(path,manifest)
            session=q.add_session(scene,dict(id=manifest['id'],manifest=str(path)),None)
            with q.hold_preview(): p.session_index=0
            q.load_session(p,session)
            view=dict(matched=list(range(len(table))),table_visible=list(range(len(table))),hidden={},settings=q.session_settings(p))
            q.science.write_json(folder/'view.json',view); session.view=str(folder/'view.json')
            session.count=len(table); session.matched=len(table); session.visible=len(table)
            session.preview_json=json.dumps(q.science.preview(table,list(range(len(table))),table.colnames,0))
            p.show_mapping=True; p.show_result_columns=False
            p.sort_column='velocity'; p.sort_direction='DESC'; p.result_page_display=2
            assert json.loads(session.preview_json)['page']==1 and q.active is None
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            state=9; return .8
        if state==9:
            bpy.ops.screen.screenshot(filepath=str(OUT/'results.png'))
            bpy.context.window.event_simulate(type='RET',value='PRESS')
            bpy.context.window.event_simulate(type='RET',value='RELEASE')
            state=10; return .5
        assert state==10 and confirmations==3
        (OUT/'gui.json').write_text(json.dumps(dict(native_keyboard_confirmations=confirmations)),encoding='utf-8')
        print('CONDITIONS_GUI_CAPTURED',flush=True)
    except Exception:
        print(traceback.format_exc(),flush=True)
    bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(step,first_interval=2)
