"""Bounded Conditions builder checks in Blender, without a network query."""
from regression_paths import setup_project as check_setup_project
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q, catalogue_results as science

viewer.register();check_setup_project()
p=bpy.context.scene.frelled_catalogues
assert not p.rules
assert q.filter_value_label('LT')=='Upper limit'
assert q.filter_value_label('BETWEEN')=='Lower limit'
assert q.filter_value_label('CONTAINS')=='String'

for name,unit,ucd in [('velocity','km / s','spect.dopplerVeloc'),
                      ('magnitude','mag','phot.mag'),('object','', 'meta.id')]:
    col=p.columns.add(); col.name=name; col.unit=unit; col.ucd=ucd

assert bpy.ops.frelled.catalogue_action(action='RULE',index=0)=={'FINISHED'}
first=p.rules[0]; first.column='velocity'
assert first.stage=='POST' and first.parent==0
assert 'm/s' in {item[0] for item in q.rule_unit_items(first,bpy.context)}
first.unit_choice='m/s'
assert first.unit=='m/s'
first.unit_choice='CUSTOM'; first.unit='cm/s'
assert first.unit_choice=='CUSTOM' and first.unit=='cm/s'
first.unit_choice='m/s'
first.stage='PRE'

assert bpy.ops.frelled.catalogue_action(action='GROUP',index=0)=={'FINISHED'}
group=p.rules[1]; group_id=group.id; group.stage='PRE'; group.logic='ANY'
assert bpy.ops.frelled.catalogue_action(action='RULE',index=group_id)=={'FINISHED'}
child=p.rules[2]; child.column='object'; child.op='KNOWN'
assert child.parent==group_id and child.stage=='PRE'
assert bpy.ops.frelled.catalogue_action(action='GROUP',index=group_id)=={'FINISHED'}
nested=p.rules[3]; nested_id=nested.id
assert bpy.ops.frelled.catalogue_action(action='RULE',index=nested_id)=={'FINISHED'}
leaf=p.rules[4]; leaf.column='magnitude'; leaf.op='LT'; leaf.value='14'
assert leaf.stage=='PRE' and leaf.parent==nested_id
group.stage='POST'
assert all(r.stage=='POST' for r in p.rules if r.id in (group_id,nested_id,leaf.id))
assert first.stage=='PRE'

before=science.rule_tree(q.rules(p),'PRE')
after=science.rule_tree(q.rules(p),'POST')
assert len(before['children'])==1 and len(after['children'])==1
assert len(after['children'][0]['children'])==2

assert bpy.ops.frelled.catalogue_action(action='REMOVE_GROUP',index=1)=={'FINISHED'}
assert len(p.rules)==1 and p.rules[0].id==first.id
assert bpy.ops.frelled.catalogue_action(action='GROUP',index=0)=={'FINISHED'}
assert len(science.rule_tree(q.rules(p),'POST')['children'])==0

print('CONDITIONS_CHECKS_PASSED',flush=True)
