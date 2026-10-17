from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_results.py');s=p.read_text(encoding='utf-8')
s=s.replace("        rows.append(dict(provider=provider,name=str(name or identity or ('Row '+str(i+1))),", "        label=name if name is not None and str(name) else identity if identity is not None else 'Row '+str(i+1)\n        rows.append(dict(provider=provider,name=str(label),")
s=s.replace("catalogue_id=str(identity) if identity is not None else str(i),brightness=brightness,", "catalogue_id=str(identity) if identity is not None else str(name) if name is not None and str(name) else str(i),brightness=brightness,")
s=s.replace("(v if r.get('brightness_kind')=='MAGNITUDE' else -v),r['row_key'])", "(v if r.get('brightness_kind')=='MAGNITUDE' else -v),r.get('catalogue_id',''),r['row_key'])")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/tools/check_catalogue_core.py');s=p.read_text(encoding='utf-8')
s=s.replace("(OUT/'checks.json').write_text", "ties=[dict(chain[0],catalogue_id='z',brightness=12.,brightness_key='B',brightness_kind='MAGNITUDE'),dict(chain[1],catalogue_id='a',brightness=12.,brightness_key='B',brightness_kind='MAGNITUDE')]\ncheck('equal_brightness_uses_stable_identity',r.suppress(ties,5,20)['chain:0']['representative']=='chain:1')\nzero_name=Table(dict(ra=[0.],dec=[0.],name=np.array([0],dtype='int64')))\nzero_row=r.mapped_rows(zero_name,dict(ra='ra',dec='dec',name='name'),'TEST','zero')[0]\ncheck('numeric_name_identity_zero_preserved',zero_row['name']=='0' and zero_row['catalogue_id']=='0')\n(OUT/'checks.json').write_text")
p.write_text(s,encoding='utf-8')
