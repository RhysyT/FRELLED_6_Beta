from pathlib import Path
p=Path('FRELLED 6/tools/check_catalogue_agreement_live.py');s=p.read_text(encoding='utf-8')
s=s.replace("spec=dict(provider=provider,table=preset['table'],columns=r.columns(table),mapping=mapping,retrieve=table.colnames,remote_conditions=node)\n    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.02))+' AND '+fence", "tree=dict(logic='ALL',children=[node,dict(column=identity,op='IN',value=json.dumps([r.scalar(v) for v in table[identity]]))])\n    spec=dict(provider=provider,table=preset['table'],columns=r.columns(table),mapping=mapping,retrieve=table.colnames,remote_conditions=tree)\n    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.02))")
p.write_text(s,encoding='utf-8')
