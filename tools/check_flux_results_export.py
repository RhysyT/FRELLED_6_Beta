"""Bounded ASCII export and result-snapshot checks using a saved test viewer."""
from regression_paths import work as check_work
from pathlib import Path
from datetime import datetime
import json
import sys
import bpy
import blf

ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('flux-export')
OUT.mkdir(parents=True)
sys.path.insert(0,str(ROOT/'FRELLED 6'))
import viewer
from viewer import flux_sum as flux, regions, project_folder
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(Path(check_work('flux-sum/latest-run.txt').read_text())/'viewer.blend'),use_scripts=False)
scene=bpy.context.scene
owner=scene.objects['Flux_001']
cloud=flux.objects(scene)[0]
checks=[]
def check(value,name):
    assert value,name
    checks.append(name)
def select(*objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.hide_set(False);ob.select_set(True)
    if objects: bpy.context.view_layer.objects.active=objects[-1]

select(owner)
snapshot=flux.result_snapshot(bpy.context,True)
check(len(snapshot['results'])==1,'selected regional result snapshot')
check(Path(flux.results_path(snapshot)).name=='Flux_001_SumFlux.txt','regional default filename')
check(Path(flux.results_path(snapshot)).parent==project_folder.output_directory(scene,'Regions'),'default Regions directory')
text=flux.results_text(snapshot)
check('Raw sum:' in text and 'Gaussian beam:' in text and 'Arbitrary at ' in text,'simple displayed result formatting')
check(not text.lstrip().startswith(('{','[')),'text export is not JSON')
encoded=json.dumps(snapshot)
out=OUT/'Flux_001_SumFlux.txt'
check(bpy.ops.frelled.flux_results_save(filepath=str(out),snapshot=encoded)=={'FINISHED'},'save operator writes selected destination')
check(out.read_text(encoding='ascii')==text,'ASCII text matches displayed report lines')
owner['frelled_flux_result']=cloud['frelled_flux_result']
select()
again=OUT/'selection-changed.txt'
check(bpy.ops.frelled.flux_results_save(filepath=str(again),snapshot=encoded)=={'FINISHED'},'save survives file-browser selection changes')
check(again.read_bytes()==out.read_bytes(),'saved content remains frozen')
select(cloud)
cloud_snapshot=flux.result_snapshot(bpy.context)
check(Path(flux.results_path(cloud_snapshot)).name=='Flux_001_SumFlux.txt','cloud default uses owner region name')
check(cloud_snapshot['results'][0]['name']==cloud.name,'cloud display name retained in export')
multi=json.loads(encoded)
second=json.loads(encoded)['results'][0];second['name']='Second_001';second['region_name']='Second_001'
multi['results'].append(second);multi['selected_count']=2
check('Second_001' in flux.results_text(multi) and '\n\n' in flux.results_text(multi),'two displayed results have separated text blocks')
unicode_snapshot=json.loads(encoded)
unicode_snapshot['results'][0]['name']='Gálaxy_001'
unicode_snapshot['results'][0]['result']['warnings']=['Scale: 5 µJy. Offset: −2°. Label: α.']
ascii_text=flux.results_text(unicode_snapshot)
check('Galaxy_001' in ascii_text and '5 uJy' in ascii_text and '-2 deg' in ascii_text,'readable ASCII for common astronomical characters')
check('\\u03b1' in ascii_text,'unusual Unicode is retained as explicit ASCII escape')
ascii_text.encode('ascii')
blf.size(0,11)
line='BUNIT is not a recognised unit. Beam-normalised values retain the declared data unit, with no Jy assumption.'
measure=lambda text:blf.dimensions(0,text)[0]
width=600
check(len(line)>76 and flux.wrapped_result_lines(line,width,measure)==[line],'long proportional-font line uses full width')
wrapped=flux.wrapped_result_lines(line+' '+line,width,measure)
check(len(wrapped)>1 and all(measure(part)<=width for part in wrapped),'overlong notes wrap at measured width')
check(' '.join(wrapped)==line+' '+line,'wrapping retains words and spacing')
viewer.unregister();viewer.register();viewer.unregister()
check(not hasattr(bpy.types,'FRELLED_OT_flux_results_save'),'save operator registration cleanup')
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
(check_work('flux-sum/latest-text-export.txt')).write_text(str(OUT))
print('RESULT EXPORT CHECKS PASSED:',len(checks),'Evidence:',OUT)
