from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\tools\check_catalogue_core.py')
t=p.read_text(encoding='utf-8')
old="writeto(from_table(binary),str(OUT/'binary-long.vot'),tabledata_format='binary')"
new="""import base64,struct
encoded=base64.b64encode(struct.pack('>qq',9223372036854770001,-9223372036854775808)).decode()
(OUT/'binary-long.vot').write_text('<VOTABLE version="1.3" xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE><FIELD name="id" datatype="long"><VALUES null="-9223372036854775808"/></FIELD><DATA><BINARY><STREAM encoding="base64">'+encoded+'</STREAM></BINARY></DATA></TABLE></RESOURCE></VOTABLE>',encoding='utf-8')"""
assert old in t
p.write_text(t.replace(old,new),encoding='utf-8')

