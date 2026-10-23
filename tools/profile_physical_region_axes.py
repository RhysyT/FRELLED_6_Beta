"""Compare region-axis science and drawing cost using the same M33 bounds."""
import cProfile
import json
from pathlib import Path
import pstats
import sys
import time
import bpy
import numpy as np

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT=work_paths.directory('Physical region axes')
label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'current'
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import regions,region_axes,project_folder
viewer.register()
scene=bpy.context.scene;scene['frelled_viewer']=True
scene.frelled_analysis.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
project_folder.set_directory(scene,str(OUT/'Profile project'))
target=regions.create(bpy.context,'Profile_001','CUBOID',(150,80,135),np.diag((120,80,100)))
for ob in bpy.context.selected_objects:ob.select_set(False)
target.select_set(True);bpy.context.view_layer.objects.active=target
p=scene.frelled_mapping.axes;p.distance=.84;p.distance_unit='Mpc'
results={}
for mode in ('WCS','PHYSICAL'):
    p.coordinate_mode=mode
    profile=cProfile.Profile()
    start=time.perf_counter()
    profile.runcall(region_axes.generate,bpy.context)
    seconds=time.perf_counter()-start
    stats=pstats.Stats(profile)
    functions=[dict(file=Path(key[0]).name,line=key[1],name=key[2],calls=value[1],
                    own_seconds=value[2],cumulative_seconds=value[3]) for key,value in stats.stats.items()]
    functions.sort(key=lambda item:item['cumulative_seconds'],reverse=True)
    results[mode]=dict(seconds=seconds,top=functions[:30],
        relevant=[item for item in functions if item['name'] in
                  ('build_model','draw_collection','evaluate','spherical_offsets_to','transform_to','edge_values','crossings')])
    print(f'{mode}: {seconds:.3f} seconds',flush=True)
(OUT/('profile-'+label+'.json')).write_text(json.dumps(results,indent=2))
