"""Native advanced dialog confirmation and screenshots using isolated preferences."""
from pathlib import Path
import json,sys,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'work/viewer-checks/advanced-catalogues/gui'
OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q
completed=[]
original=q.FRELLED_OT_catalogue_dialog.execute
def execute(self,context):
    completed.append(context.scene.frelled_catalogues.tab)
    return original(self,context)
q.FRELLED_OT_catalogue_dialog.execute=execute
original_info=q.FRELLED_OT_catalogue_column_info.execute
def info_execute(self,context):
    completed.append('INFO');return original_info(self,context)
q.FRELLED_OT_catalogue_column_info.execute=info_execute
viewer.register();scene=bpy.context.scene;scene['frelled_viewer']=True
p=scene.frelled_catalogues
# Reuse only the small synthetic cached table from the preceding bounded checks.
fixture=ROOT/'work/viewer-checks/advanced-catalogues/blender/fixture/manifest.json'
record=json.loads(fixture.read_text());session=q.add_session(scene,dict(id=record['id'],manifest=str(fixture)),None)
q.load_session(p,session)
p.status='Column definitions loaded. Review the mappings and choose conditions.'
for name,description in (('VII/155/rc3','Third Reference Catalogue of Bright Galaxies'),
                         ('J/ApJ/861/49/table2','ALFALFA detections in the AGES field')):
    item=p.tables.add();item.name=name;item.provider='VIZIER';item.description=description
other=ROOT/'work/viewer-checks/advanced-catalogues/blender/basic/catalogue-0/manifest.json'
if other.is_file():
    entry=json.loads(other.read_text(encoding='utf-8'));q.add_session(scene,dict(id=entry['id'],manifest=str(other)),None)
view=next((ROOT/'work/query-results').glob('job-*/fixture-view.json'),None)
if view:
    session.view=str(view);v=json.loads(view.read_text())
    from viewer import catalogue_results as science
    table=science.load_table(fixture.with_name('table.vot'))
    session.preview_json=json.dumps(science.preview(table,v['visible'],table.colnames))
    session.count=len(table);session.matched=len(v['matched']);session.visible=len(v['visible'])
q.add_rule(p,column='mag',op='LE',value='15')
group=q.add_rule(p,'GROUP');group.logic='ANY'
a=q.add_rule(p,column='name',op='STARTS',value='NGC');a.parent=group.id
b=q.add_rule(p,column='mag',op='LT',value='13');b.parent=group.id
phase=0;cycle=0;tabs=['CATALOGUE','CONDITIONS','RESULTS']*2+['INFO','INFO','MAPPING_CATALOGUE','MAPPING_CONDITIONS','MAPPING_RESULTS','BROWSER','CUSTOM_CATALOGUE'];report={}
mouse='--' in sys.argv and 'mouse' in sys.argv[sys.argv.index('--')+1:]
def step():
    global phase,cycle
    try:
        window=bpy.context.window;area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            target=tabs[cycle]
            p.show_mapping=target.startswith('MAPPING_') or target=='CUSTOM_CATALOGUE';p.show_tables=target=='BROWSER'
            if target=='CUSTOM_CATALOGUE':
                p.show_columns=False;p.ra_unit_choice='CUSTOM';p.map_ra_unit='mas'
                p.spectral_unit_choice='m/s';p.dec_unit_choice='deg'
                p.spectral_frame_choice='CUSTOM';p.map_spectral_frame='Local Group'
            if target!='INFO': p.tab=target.replace('MAPPING_','') if target not in ('BROWSER','CUSTOM_CATALOGUE') else 'CATALOGUE'
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=0,y=0)
            phase=.5;return .2
        if phase==.5:
            with bpy.context.temp_override(area=area,region=region):
                if tabs[cycle]=='INFO': bpy.ops.frelled.catalogue_column_info('INVOKE_DEFAULT',column_name='name')
                else: bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase=1;return .6
        if phase==1:
            if cycle<3 or cycle>=8: bpy.ops.screen.screenshot(filepath=str(OUT/(tabs[cycle].lower()+'.png')))
            if mouse:
                if tabs[cycle]=='MAPPING_CATALOGUE':
                    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=40,y=400)
                    for _ in range(12): window.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=40,y=400)
                    report['expanded_catalogue_scrolled']=True;phase=1.5;return .4
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=390,y=31)
                window.event_simulate(type='LEFTMOUSE',value='PRESS',x=390,y=31)
                window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=390,y=31)
            else:
                window.event_simulate(type='RET',value='PRESS')
                window.event_simulate(type='RET',value='RELEASE')
            phase=2;return .6
        if phase==1.5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'mapping_catalogue_scrolled.png'))
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=390,y=31)
            window.event_simulate(type='LEFTMOUSE',value='PRESS',x=390,y=31)
            window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=390,y=31)
            phase=2;return .6
        assert len(completed)==cycle+1,('Native confirmation did not execute',completed)
        expected=tabs[cycle].replace('MAPPING_','') if tabs[cycle] not in ('BROWSER','CUSTOM_CATALOGUE') else 'CATALOGUE'
        assert completed[-1]==expected
        assert len(p.rules)==4 and p.rules[0].value=='15','Dialog choices were lost'
        cycle+=1
        if cycle<len(tabs): phase=0;return .2
        report.update(native_confirmations=cycle,tabs=completed,conditions_preserved=True,preferences_autosave=False,mouse=mouse)
    except Exception: report['failure']=traceback.format_exc();print(report['failure'],flush=True)
    (OUT/('mouse.json' if mouse else 'keyboard.json')).write_text(json.dumps(report,indent=2))
    print('ADVANCED_GUI',report,flush=True);bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(step,first_interval=2)

