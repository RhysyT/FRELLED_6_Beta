from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_services.py');s=p.read_text(encoding='utf-8')
s=s.replace("values=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable',MAXREC=int(row_limit)+1,QUERY=adql)","values=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable_plain' if provider=='GAIA' else 'votable',MAXREC=int(row_limit)+1,QUERY=adql)")
p.write_text(s,encoding='utf-8')
