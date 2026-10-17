from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s
for preset,query in [('RC3','SELECT TOP 3 "RA2000","DE2000","name","cz","BT" FROM "VII/155/rc3"'),('HIPASS','SELECT TOP 3 "RAJ2000","DEJ2000","HIPASS","RV50max","Sint" FROM "VIII/73/hicat"')]:
    folder=root/'work/viewer-checks/advanced-catalogues/live'/preset;folder.mkdir(exist_ok=True)
    try:
        table=s.fetch('VIZIER',query,folder/'sample.vot',row_limit=3,asynchronous_query=False)
        print(preset,table,flush=True)
    except Exception as exc: print(preset,str(exc),flush=True)

