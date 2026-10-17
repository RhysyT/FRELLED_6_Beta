from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer\catalogue_queries.py')
data=p.read_bytes().replace(b'\xc3\xe2\x80\x94',b'\xc3\x97')
p.write_bytes(data)
data.decode('utf-8')
print('Source UTF-8 validated.')

