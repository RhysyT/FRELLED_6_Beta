from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer\catalogue_services.py')
t=p.read_text(encoding='utf-8')
t=t.replace("        location=location.rstrip('/')\n        if valid_job",
"""        location=location.rstrip('/')
        parsed=urlparse(location); expected=urlparse(base)
        if parsed.scheme=='http' and parsed.hostname==expected.hostname:
            location=parsed._replace(scheme='https').geturl()
        if valid_job""")
t=t.replace("        else:\n            root=ET.fromstring(body)\n            key=",
"""        else:
            if not body: raise ValueError('Service returned an unsupported TAP job address: '+location)
            root=ET.fromstring(body)
            key=""")
p.write_text(t,encoding='utf-8')

