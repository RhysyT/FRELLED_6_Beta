from pathlib import Path
p=Path('FRELLED 6/tools/check_catalogue_transport.py');s=p.read_text(encoding='utf-8')
s=s.replace("folder=OUT/'expert';folder.mkdir(exist_ok=True)","from uuid import uuid4\nfolder=OUT/('expert-'+uuid4().hex);folder.mkdir()")
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/tools/check_catalogue_agreement_live.py');s=p.read_text(encoding='utf-8')
s=s.replace("sql='SELECT '+','.join(quote(n) for n in table.colnames)+' FROM '+s.native_identifier(provider,preset['table'],True)+' WHERE '+fence+' AND '+r.compile_condition(node,{c['name']:c for c in r.columns(table)},quote)","spec=dict(provider=provider,table=preset['table'],columns=r.columns(table),mapping=mapping,retrieve=table.colnames,remote_conditions=node)\n    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.02))+' AND '+fence")
p.write_text(s,encoding='utf-8')
