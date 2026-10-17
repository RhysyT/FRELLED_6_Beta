from pathlib import Path
p=Path('FRELLED 6/tools/check_catalogue_core.py');s=p.read_text(encoding='utf-8')
s=s.replace("(OUT/'checks.json').write_text", """revealed=dict(view,visible=[0,1,3],settings=dict(mapping=mapping,suppression=dict(show_hidden=True)))
revealed['hidden']={'0':dict(reason='nearby',name='NGC 1',representative='fixture:1')}
revealed_html=Path(h.snapshot(OUT/'revealed',table,dict(manifest,provider='SIMBAD',mapping={}),revealed,['name'])).read_text(encoding='utf-8')
check('html_reveal_matches_blender','\\\"showHidden\\\": true' in revealed_html and '3 selected in FRELLED' in revealed_html)
check('html_uses_current_mappings','sim-id?Ident=' in revealed_html)
check('html_representative_identity','r.hidden.representative' in revealed_html)
check('editable_major_aliases',len(r.suppress([dict(chain[0],name='survey',aliases='IC 42'),dict(chain[1],name='b')],5,20))==1)
(OUT/'checks.json').write_text""")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/tools/check_catalogue_blender.py');s=p.read_text(encoding='utf-8')
s=s.replace("try: raises('missing_cache_reported',lambda:q.load_session(p,session))", "try:\n    raises('missing_cache_reported',lambda:q.load_session(p,session))\n    p.session_index=1;q.load_session(p,p.sessions[1])\n    request=q.evaluation_request(bpy.context)\n    check('missing_other_cache_still_filterable',len(request['sessions'])==1)\n    check('missing_cache_markers_participate_as_existing',bool(request['existing']))")
p.write_text(s,encoding='utf-8')
