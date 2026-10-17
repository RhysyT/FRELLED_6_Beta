from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_queries.py');s=p.read_text(encoding='utf-8')
s=s.replace("    item.owner_name=manifest['owner']; item.is_cursor=owner is None", "    item.owner_name=manifest['owner']; item.is_cursor=owner is None\n    item.participate=any(c.get('frelled_catalogue_session')==record['id'] for c in query_markers.collections(scene))")
s=s.replace("    sessions=[]\n    for session in p.sessions:", "    sessions=[]; excluded=set()\n    for session in p.sessions:\n        if session.result_id!=current.result_id and not session.participate:\n            excluded.add(session.result_id); continue")
s=s.replace("existing=existing_rows(scene,owner_keys,managed),", "existing=existing_rows(scene,owner_keys,managed|excluded),")
s=s.replace("    hidden=answer.get('existing_hidden',{})\n    for coll", "    hidden=answer.get('existing_hidden',{})\n    existing_keys={r['row_key'] for r in request.get('existing',[])}\n    for coll")
s=s.replace("        if coll in staged: continue\n        owner=", "        if coll in staged or not any('existing:'+ob.name in existing_keys for ob in coll.objects): continue\n        owner=")
s=s.replace("            session.view=report['view']; session.preview_json", "            if count is not None and report['mapping_confirmed']: session.participate=True\n            session.view=report['view']; session.preview_json")
s=s.replace("    suppressed:IntProperty()\n", "    suppressed:IntProperty()\n    participate:BoolProperty(name='Include result',default=False,description='Include this cached result alongside the selected result when applying markers and hiding nearby objects')\n")
s=s.replace("class FRELLED_UL_catalogue_sessions(bpy.types.UIList):\n    def draw_item(self,context,layout,data,item,icon,active_data,active_propname,index):\n        layout.label(text=item.name,icon='OUTLINER_COLLECTION')", "class FRELLED_UL_catalogue_sessions(bpy.types.UIList):\n    def draw_item(self,context,layout,data,item,icon,active_data,active_propname,index):\n        row=layout.row(align=True)\n        if index==getattr(active_data,active_propname): row.label(text='',icon='RADIOBUT_ON')\n        else: row.prop(item,'participate',text='')\n        row.label(text=item.name,icon='OUTLINER_COLLECTION')")
s=s.replace("            button(layout,'Load selected result','LOAD')", "            layout.label(text='The selected result and checked results participate in marker updates and nearby-object filtering.')\n            button(layout,'Load selected result','LOAD')")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/tools/check_catalogue_blender.py');s=p.read_text(encoding='utf-8')
a=s.index('# Reopen uses the saved references')
s=s[:a]+'''# A large unapplied cache must not block importing another selected result.
large=Table(dict(name=['cached '+str(i) for i in range(1001)],ra=np.zeros(1001),dec=np.zeros(1001)))
large_folder=OUT/'large-unapplied';large_folder.mkdir(exist_ok=True)
r.save_table(large,large_folder/'table.vot')
large_manifest=dict(manifest,id='large-unapplied',count=1001,columns=r.columns(large),mapping=dict(ra='ra',dec='dec',name='name'))
r.write_json(large_folder/'manifest.json',large_manifest)
large_session=q.add_session(scene,dict(id='large-unapplied',manifest=str(large_folder/'manifest.json')),None)
request=q.evaluation_request(bpy.context)
check('unapplied_large_cache_not_participating',not large_session.participate and all(s['id']!='large-unapplied' for s in request['sessions']))
run('APPLY');check('small_selection_with_large_cache_applies',p.sessions[0].visible==2)
prior=markers.collections(scene);large_session.participate=True
request=q.evaluation_request(bpy.context);answer=worker.evaluate(htmlout,request)
raises('opted_in_large_cache_hits_allowance',lambda:q.staged_apply(scene,request,answer))
check('opt_in_allowance_preserves_markers',markers.collections(scene)==prior)
# Explicitly excluded saved batches preserve their suppression flags and style.
p.sessions[1].participate=False
basic_batch=next(c for c in prior if c.get('frelled_catalogue_session')==records[0]['id'])
basic_marker=next(ob for ob in basic_batch.objects if ob.get('frelled_query_marker'))
basic_marker['frelled_query_suppressed']=True;basic_batch['frelled_query_colour']=[.2,.3,.4]
large_session.participate=False;p.sessions.remove(len(p.sessions)-1)
run('APPLY')
check('excluded_batch_preserved',basic_batch in markers.collections(scene) and basic_marker['frelled_query_suppressed'] and np.allclose(basic_batch['frelled_query_colour'],[.2,.3,.4]))
p.sessions[1].participate=True
''' +s[a:]
p.write_text(s,encoding='utf-8')
