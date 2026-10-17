from pathlib import Path
import json, bpy
out=Path(__file__).resolve().parents[1]/'work/viewer-checks/region-refinements'
out.mkdir(parents=True,exist_ok=True)
result={}
for key,group in [('view',bpy.context.preferences.view),('inputs',bpy.context.preferences.inputs),('filepaths',bpy.context.preferences.filepaths)]:
    result[key]={p.identifier:str(getattr(group,p.identifier)) for p in group.bl_rna.properties
                 if any(s in p.identifier for s in ('color','stat','script','drag','select'))}
result['open_mainfile']={p.identifier:str(p.default) for p in bpy.ops.wm.open_mainfile.get_rna_type().properties
                       if hasattr(p,'default') and ('script' in p.identifier or 'load' in p.identifier)}
result['keyconfigs']={}
for config in bpy.context.window_manager.keyconfigs:
    rows=[]
    for km in config.keymaps:
        if km.space_type!='VIEW_3D' and km.name not in ('Object Mode','3D View Tool: Select Box','3D View Tool: Select'):continue
        for item in km.keymap_items:
            if item.type in ('RIGHTMOUSE','EVT_TWEAK_R'):
                rows.append((km.name,item.idname,item.type,item.value,item.active))
    result['keyconfigs'][config.name]=rows
(out/'probe.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
