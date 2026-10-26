"""Background Blender watchdog, finished-result and remote-cleanup checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import json
import sys
from unittest.mock import patch
import bpy
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
REPORT=check_work('viewer-checks/query-network'); REPORT.mkdir(parents=True,exist_ok=True)
OUT=REPORT/'lifecycle-fixture'; OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import query_import
viewer.register();check_setup_project(); scene=bpy.context.scene; scene['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
class Process:
    def __init__(self,done=False): self.done=done
    def poll(self): return 0 if self.done else None
class Tree:
    def __init__(self,*args): self.stopped=False; self.closed=False; self.command=None
    def start(self,command,log): self.command=command; return Process(True)
    def stop(self): self.stopped=True
    def close(self): self.closed=True

def job(done=False):
    return dict(scene=scene,directory=OUT,process=Process(done),tree=Tree(),log=None,
                started=0,last_activity=0,progress_stamp=None,entries=[],request={'providers':['NED']})
(OUT/'result.json').write_text(json.dumps({'results':[]}),encoding='utf-8')
finished=job(True); query_import.active=finished
with patch.object(query_import.time,'monotonic',return_value=1000),patch.object(query_import,'commit') as commit:
    query_import.poll()
check('finished_result_after_old_deadline',commit.call_count==1 and query_import.active is None and not finished.get('commit_error'))
running=job(); query_import.active=running
(OUT/'progress.json').write_text(json.dumps({'status':'NED page executing'}),encoding='utf-8')
with patch.object(query_import.time,'monotonic',return_value=1000): value=query_import.poll()
check('active_async_heartbeat_extends_watchdog',value==.1 and query_import.active is running and running['last_activity']==1000 and scene.frelled_queries.status=='NED page executing')
with patch.object(query_import.time,'monotonic',return_value=1300),patch.object(query_import,'remote_cleanup'):
    query_import.poll()
check('inactive_worker_still_stopped',query_import.active is None and running['process'].done is False and 'four minutes' in scene.frelled_queries.status)
cancelled=job(); tree=cancelled['tree']; query_import.active=cancelled
with patch.object(query_import,'remote_cleanup') as cleanup:
    query_import.cancel()
check('cancel_stops_worker_and_requests_remote_cleanup',query_import.active is None and tree.stopped and tree.closed and cleanup.call_count==1)
state=OUT/'tap-job.json'; state.write_text(json.dumps({'url':'https://ned.ipac.caltech.edu/tap/async/42'}),encoding='utf-8')
with patch.object(query_import,'ProcessTree',Tree):
    query_import.remote_cleanup(job())
check('remote_cleanup_contained_helper',len(query_import.cleanup_jobs)==1 and '--cleanup' in query_import.cleanup_jobs[0]['tree'].command and str(state) in query_import.cleanup_jobs[0]['tree'].command)
value=query_import.cleanup_poll()
check('cleanup_helper_handles_closed',value is None and not query_import.cleanup_jobs)
state.unlink()
(REPORT/'lifecycle.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_NETWORK_LIFECYCLE_CHECKS',len(report))

