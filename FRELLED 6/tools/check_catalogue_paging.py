"""Exercise complete preview traversal and its native dialogue without services/FITS."""
from pathlib import Path
import json
import sys
import traceback
import numpy as np
from astropy.table import Table
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/advanced-catalogues'/('results-paging-single-row' if '--single-row' in sys.argv else 'results-paging')
OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q, catalogue_results as science

report={'checks':{}}
def check(name,value):
    assert value,name
    report['checks'][name]=True

viewer.register()
main=bpy.context.window
scene=bpy.context.scene
scene['frelled_viewer']=True
p=scene.frelled_catalogues
long_name='A deliberately longer column heading for an integrated measurement'
names=['ID','RA','Dec','W50','Mass','Type','Flux','Magnitude',
       long_name,'Another extended measurement heading for the same galaxy',
       'Velocity','Distance','Quality','Survey','Name','Flag','Last column']
table=Table({name:np.arange(90)+1000*j for j,name in enumerate(names)})
table['W50'].unit='km/s'
table['Mass'].unit='solMass'
table[long_name].unit='Jy km/s'
folder=OUT/'fixture'; folder.mkdir(exist_ok=True)
science.save_table(table,folder/'table.vot')
matched=list(range(15,90,2))
(folder/'view.json').write_text(json.dumps(dict(matched=matched,hidden={'15':dict(reason='Fixture marker suppression',name='Representative')})))
(folder/'manifest.json').write_text('{}')
with q.hold_preview():
    p.provider='VIZIER'; p.table_name='paging-fixture'; p.schema_key=p.provider+'|'+p.table_name
    q.set_columns(p,science.columns(table),retrieve=names,display=names)
    session=p.sessions.add(); session.result_id='paging-fixture'; session.name='Paging fixture'
    session.manifest=str(folder/'manifest.json'); session.view=str(folder/'view.json')
    session.count=len(table); session.matched=session.visible=len(matched)
    p.session_index=0; p.loaded_id=session.result_id; p.tab='RESULTS'
q.browse_cached(p,session)
def preview(): return json.loads(session.preview_json)

def numerical_checks():
    check('source_identity_retained',preview()['rows'][0]['index']==15)
    check('display_number_starts_at_one',preview()['rows'][0]['number']==1)
    check('suppressed_marker_kept_in_table',bool(preview()['rows'][0]['suppression']))
    columns,widths,spans=q.result_column_layout(p)
    report['column_layout']=dict(widths=widths,spans=spans,window_width=main.width,scale=bpy.context.preferences.system.ui_scale)
    check('all_selected_columns_partitioned',[c.name for a,b in spans for c in columns[a:b]]==names)
    check('long_headings_reduce_page_count',len({b-a for a,b in spans[:-1]})>1)
    check('headings_fit_budget',all(sum(widths[a:b])<=q.DIALOG_WIDTH-120+1 for a,b in spans))
    visited={}; row_ids=[]; numbers=[]
    for row_page in range(q.result_pages(p)):
        p.result_page_display=row_page+1
        first=preview()
        row_ids.extend(r['index'] for r in first['rows']); numbers.extend(r['number'] for r in first['rows'])
        for column_page in range(len(spans)):
            p.result_column_page_display=column_page+1
            current=preview()
            check(f'column_page_{row_page}_{column_page}_preserves_rows',current['page']==row_page)
            for r in current['rows']:
                values=visited.setdefault(r['index'],{})
                for name,value in zip(current['columns'],r['values']):
                    assert name not in values,'Column repeated across pages'
                    values[name]=value
    check('every_filtered_row_once',row_ids==matched)
    check('continuous_numbers_all_pages',numbers==list(range(1,len(matched)+1)))
    check('entire_filtered_table_accessible',all(list(values)==names and all(value==int(table[name][i]) for name,value in values.items()) for i,values in visited.items()))
    p.sort_column='ID'; p.descending=True
    check('sort_resets_row_page',p.page==0)
    sorted_ids=[]; sorted_numbers=[]
    for page in range(q.result_pages(p)):
        p.result_page_display=page+1
        sorted_ids.extend(r['index'] for r in preview()['rows'])
        sorted_numbers.extend(r['number'] for r in preview()['rows'])
    check('sorted_rows_contiguous',sorted_ids==matched[::-1] and sorted_numbers==list(range(1,len(matched)+1)))
    p.result_page_display=999; p.result_column_page_display=999
    check('row_upper_bound',p.page==q.result_pages(p)-1)
    check('column_upper_bound',p.result_column_page==len(spans)-1)
    p.result_page_display=1; p.result_column_page_display=1
    bpy.ops.frelled.catalogue_action(action='DETAIL',index=preview()['rows'][0]['index'])
    check('details_target_source_row',preview()['detail']['ID']==matched[-1] and p.detail_index==matched[-1])
    check('details_include_all_columns',list(preview()['detail'])==names)
    p.result_column_page_display=2
    check('column_page_does_not_move_rows',p.page==0 and not p.show_detail)
    q.all_columns_set('display')(p,False)
    check('empty_display_clamps_column_page',p.result_column_page==0 and preview()['columns']==[])
    check('empty_display_preserves_rows',len(preview()['rows'])==8 and preview()['rows'][0]['number']==1)
    p.columns[-1].display=True
    check('single_column_accessible',preview()['columns']==[names[-1]])
    q.all_columns_set('display')(p,True)
    check('no_worker_started',q.active is None)
    check('paging_does_not_change_export_settings',q.session_settings(p)['display']==names and q.session_settings(p)['sort']=='')
    # Reset the GUI example to unsorted page 1, source row 16 first.
    p.sort_column=''; p.descending=False; p.result_page_display=1; p.result_column_page_display=1

def save(kind):
    (OUT/(kind+'.json')).write_text(json.dumps(report,indent=2))
    print('RESULTS_PAGING',kind,len(report['checks']),'checks passed' if 'failure' not in report else report['failure'],flush=True)

if '--gui' not in sys.argv:
    try:
        numerical_checks()
        viewer.unregister(); viewer.register(); viewer.unregister()
        check('registration_cycle',True)
    except Exception:
        report['failure']=traceback.format_exc()
        raise
    finally: save('background')
else:
    # Capture labels/button identities while still drawing native UILayouts.
    labels=[]; buttons=[]; original_label=q.text_label; original_button=q.button
    def label(layout,**kwargs):
        labels.append(kwargs.get('text',''))
        return original_label(layout,**kwargs)
    def button(layout,text,action,index=0,**kwargs):
        buttons.append((text,action,index))
        return original_button(layout,text,action,index,**kwargs)
    q.text_label=label; q.button=button
    area=next(a for a in main.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    phase=0
    def shot(name):
        with bpy.context.temp_override(window=main): bpy.ops.screen.screenshot(filepath=str(OUT/name))
    def step():
        global phase
        try:
            if phase==0:
                with bpy.context.temp_override(window=main,area=area,region=region): bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            elif phase==1:
                check('row_page_label',p.bl_rna.properties['result_page_display'].name=='Page (rows)')
                check('column_page_label',p.bl_rna.properties['result_column_page_display'].name=='Page (columns)')
                check('native_first_row_identity',('1 *','DETAIL',15) in buttons)
                shot('page-1.png'); labels.clear(); buttons.clear()
                p.result_page_display=2; p.result_column_page_display=2
            elif phase==2:
                check('open_dialogue_refreshes_rows',('9','DETAIL',31) in buttons)
                check('open_dialogue_refreshes_columns',long_name+' (Jy km / s)' in labels)
                shot('page-2.png'); labels.clear(); buttons.clear()
                p.result_page_display=999; p.result_column_page_display=999
            elif phase==3:
                check('last_row_drawn',('38','DETAIL',89) in buttons)
                check('last_column_drawn','Last column' in labels)
                shot('last-page.png'); labels.clear(); buttons.clear()
                bpy.ops.frelled.catalogue_action(action='DETAIL',index=89)
            elif phase==4:
                check('native_details_original_identity','Selected row details (catalogue row 90)' in labels)
                shot('details.png')
                main.event_simulate(type='ESC',value='PRESS'); main.event_simulate(type='ESC',value='RELEASE')
            elif phase==5:
                check('popup_cleanup',not q._DIALOG_REGIONS)
                check('gui_no_worker_started',q.active is None)
                viewer.unregister(); viewer.register(); viewer.unregister()
                check('gui_registration_cycle',True)
                save('gui')
                with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
                return None
            phase+=1
            return 1.5
        except Exception:
            report['failure']=traceback.format_exc(); save('gui')
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
            return None
    bpy.app.timers.register(step,first_interval=2)
