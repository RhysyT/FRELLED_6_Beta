"""M33 saved-viewer upgrades, live uniform updates, both modes and components."""
from pathlib import Path
import sys,json,copy
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/live-log-m33'
import viewer
from viewer import modes,volumes,geometry,jobs,components
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/multi-volume-implementation/M33-multi-review.blend'),use_scripts=False)
s=bpy.context.scene;p=s.frelled
def groups():return [g for g in bpy.data.node_groups if g.get('frelled_owner')==s.get('frelled_dataset')]
def finish():
    while jobs.active or modes.active_build:jobs.poll_job();modes.poll()
def resources():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images')}
before=resources();modes.reopen(s);assert resources()==before
assert all(g.get('frelled_appearance_version')==6 and tuple(g.nodes['Display parameters 0'].image.size)==(6,1) for g in groups())
checks={'old_both_modes_upgrade_same_resources':True}
for mode in ('3D','2D'):
    modes.request_mode(s,mode);finish()
    for i in range(2):
        volumes.select(s,i);p.log_scale=True;p.independent_colours=True;p.colour_log=True
        p['live_low']=.002;p['live_high']=.3;p['colour_low']=.2;p['colour_high']=.004
        geometry.set_appearance(s)
checks['both_modes_both_entries']=True
modes.request_mode(s,'3D');finish();volumes.structural(s,'component',component=True);finish()
assert components.enabled(s),p.status
before=resources();signature={g.name:[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in g.links] for g in groups()}
for value in (.003,.004,.007,.003):
    p['live_low']=value;geometry.set_appearance(s)
assert before==resources()
assert signature=={g.name:[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in g.links] for g in groups()}
checks['sliders_reuse_resources_and_links']=True
# Rebuild an exposed component group in place, as for a saved v5 component view.
for g in groups():g['frelled_appearance_version']=5
volumes.update_all(s)
for g in groups():
    if any(item.name=='Component colour' for item in g.interface.items_tree):
        out=next(n for n in g.nodes if n.type=='GROUP_OUTPUT')
        assert all(out.inputs[key].is_linked for key in ('Component colour','Component alpha','Use component'))
checks['component_outputs_reconnected']=True
saved=copy.deepcopy(volumes.entries(s));appearance=modes.snapshot(s)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-upgraded.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-upgraded.blend'),use_scripts=False)
s=bpy.context.scene;p=s.frelled;modes.reopen(s)
assert saved==volumes.entries(s) and modes.snapshot(s)==appearance and components.enabled(s)
assert all(g.get('frelled_appearance_version')==6 and len(g.nodes['Display parameters 0'].image.pixels)==24 for g in groups())
checks['component_save_reopen']=True
(OUT/'migration.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
