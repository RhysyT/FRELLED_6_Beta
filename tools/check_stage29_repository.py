"""Isolated repository inspection, list completeness and confirmed asynchronous deletion."""
import json
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
from PIL import Image
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (asset_store, cache, image_repository as repository, project_management as pm,
                    operations, saving, scalar_encoding, work_paths)
OUT = work_paths.directory('Stage29 Repository')


def create_bundles(count=23):
    rows = []
    for index in range(count):
        storage = list(scalar_encoding.FORMATS)[index % 4]
        source = OUT/f'input-{index:02d}.fits'
        fits.writeto(source, np.arange(4, dtype='f4').reshape(1,2,2), overwrite=True)
        directory = repository.root()/(f'input-{index:02d}__export__'+uuid4().hex)
        directory.mkdir()
        code, suffix, dtype = scalar_encoding.FORMATS[storage]
        path = directory/('XY_00000'+suffix)
        pixels = scalar_encoding.quantize(np.array([[0.,.25],[.5,1.]]), storage)
        if storage.startswith('PNG'):
            Image.fromarray(pixels).save(path)
        else:
            import OpenImageIO as oiio
            spec = oiio.ImageSpec(2,2,1,oiio.FLOAT); spec.channelnames=['Y']
            image = oiio.ImageOutput.create(str(path))
            assert image.open(str(path),spec)
            assert image.write_image(pixels[...,None])
            image.close()
        request = dict(version=2, operation='export', source=str(source), source_identity=cache.identity(source),
                       exporter=cache.exporter_id(), settings=dict(low=0.,high=4.,log=False),
                       storage=storage, projections=['XY'], sparse_factor=0)
        result = dict(version=2,success=True,source=str(source),settings=request['settings'],
                      shape=[1,2,2],hdu=0,encoding=code,storage=storage,sparse_factor=0,
                      indices={'XY':[0]},projections={'XY':[str(path)]})
        asset_store.publish(directory,request,result)
        rows.append(dict(id=repository.register(directory),directory=str(directory),source=str(source),
                         size=path.stat().st_size,users=[]))
    return rows


def finish():
    deadline = time.monotonic()+30
    while pm._scan or pm._deletion:
        assert time.monotonic()<deadline, 'Management operation timed out'
        if pm._deletion: pm.delete_tick()
        if pm._scan: pm.scan_tick()
        time.sleep(.005)


def main():
    checks = []
    def check(label, condition):
        assert condition, label
        checks.append(label)
    os.environ['FRELLED_IMAGE_REPOSITORY'] = str(work_paths.job('repository-check')/'repository')
    viewer.register()
    bpy.context.preferences.use_preferences_save = False
    scene = bpy.context.scene; scene['frelled_viewer']=True
    p = scene.frelled_management
    rows = create_bundles()
    expected = {row['id'] for row in rows}
    for status in (pm.RETRIEVING,pm.DELETING):
        p.scanning=True;p.status=status
        pm.restore_progress(scene)
        check('Saved transient progress clears on startup: '+status, not p.scanning and not p.status)
    check('Empty viewer has no selected or loaded FITS', not scene.frelled.filepath and not scene.get('frelled_dataset'))
    p.index=999
    pm.FRELLED_OT_inspect_images.invoke(SimpleNamespace(ready=False,location='CENTRAL'),bpy.context,None)
    first = pm._scan
    pm.restore_progress(scene)
    check('Explicit inspection blocks FRELLED controls', operations.busy() and p.status == pm.RETRIEVING)
    check('Inspection cancellation remains available', operations.cancellation('frelled.cancel_inspection',{}))
    pm.FRELLED_OT_inspect_images.invoke(SimpleNamespace(ready=False,location='CENTRAL'),bpy.context,None)
    check('Queued repeated Inspect retains original request', pm._scan is first)
    check('New inspection resets an invalid active row', p.index==0)
    try: saving.save_project(str(OUT/'busy.blend'))
    except ValueError: check('Save cannot race explicit inspection', True)
    else: check('Save must wait',False)
    finish()
    check('Central inspection works without FITS or project', not operations.busy() and not p.status and not scene.frelled_project.directory)
    check('All mixed-format sets survive more than eight visible rows', {row.identifier for row in p.rows} == expected and len(p.rows)==23)
    check('Exact file sizes are reported for every set', {r.identifier:int(r.bytes_text) for r in p.rows} == {r['id']:r['size'] for r in rows})
    # A timer's ambient scene may change while its requesting window is busy.
    other = bpy.data.scenes.new('Unrelated context')
    pm.begin_scan(scene,'CENTRAL')
    owner = dict(pm._scan['owner'])
    bpy.context.window.scene=other
    with patch.object(pm,'show_browser') as opened:
        finish()
        check('Completion retains originating scene and window', opened.call_args.args[0]['scene']==scene and opened.call_args.args[0]['owner']==owner)
    bpy.context.window.scene=scene
    bpy.data.scenes.remove(other)
    with patch.object(pm,'show_browser',side_effect=RuntimeError('deliberate popup failure')):
        pm.begin_scan(scene,'CENTRAL');finish()
    check('Popup failure is visible and releases busy state', not operations.busy() and 'deliberate popup failure' in p.status)
    pm.begin_scan(scene,'CENTRAL');bpy.ops.frelled.cancel_inspection()
    check('Cancellation releases state without late popup', not pm._scan and not operations.busy() and not p.scanning)
    # A bounded pause verifies that filesystem work is off the Blender thread.
    started, release = threading.Event(), threading.Event()
    original = repository.delete
    def slow_delete(*args):
        started.set(); assert release.wait(10)
        return original(*args)
    with patch.object(repository,'delete',side_effect=slow_delete):
        pm.begin_delete(scene,rows[:2],repository.root())
        pm.delete_tick()
        check('Deletion worker runs asynchronously', started.wait(2) and pm._deletion is not None)
        check('Deletion greys FRELLED while its status remains active', operations.busy() and p.status==pm.DELETING)
        try: pm.idle()
        except ValueError: check('Competing management mutation is refused',True)
        else: check('Mutation must wait',False)
        release.set();finish()
    expected -= {row['id'] for row in rows[:2]}
    check('Deletion removes exactly the confirmed sets', {r.identifier for r in p.rows}==expected and all(not Path(r['directory']).exists() for r in rows[:2]))
    check('Original FITS files survive deletion', all(Path(r['source']).is_file() for r in rows))
    check('Complete post-delete scan releases busy state and status', not operations.busy() and not p.status)
    # Dependency changes are still checked inside the mutation lock.
    guarded = dict(rows[2])
    repository.save_viewer(OUT/'new-dependent.blend',OUT,{guarded['id']:False})
    pm.begin_delete(scene,[guarded],repository.root());finish()
    check('Changed dependency refuses deletion', Path(guarded['directory']).is_dir() and 'Known projects changed' in p.status)
    check('Failed deletion still lists every remaining set', {r.identifier for r in p.rows}==expected and not operations.busy())
    broken=repository.root()/'malformed-metadata';broken.mkdir()
    (broken/'bundle.json').write_text(json.dumps(dict(version=1,id='broken',request={},result={'projections':None})))
    later=create_bundles(1)[0]
    original_iterdir=Path.iterdir
    def broken_first(parent):
        paths=list(original_iterdir(parent))
        return iter(sorted(paths,key=lambda path:path!=broken)) if parent==repository.root() else iter(paths)
    with patch.object(Path,'iterdir',broken_first):
        pm.begin_scan(scene,'CENTRAL',show_browser=False);finish()
    check('Malformed metadata cannot hide a later valid set', later['id'] in {r.identifier for r in p.rows})
    check('Malformed set is identified in inspection errors', str(broken) in p.status and 'incomplete' in p.central_size)
    with patch.object(repository,'inspect',return_value=iter([{'error':'deliberate scan failure'}])):
        pm.begin_scan(scene,'CENTRAL',show_browser=False);finish()
    check('Scan failures remain visible after progress clears', p.status=='deliberate scan failure' and not operations.busy())
    pm.begin_scan(scene,'CENTRAL',warning=True,show_browser=False)
    check('Automatic periodic measurement does not lock the UI', not operations.busy())
    finish()
    viewer.unregister()
    check('Management timers and busy state clean up', not pm._scan and not pm._deletion)
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,count=len(checks),checks=checks),indent=2)+'\n')
    print('STAGE29_REPOSITORY',len(checks),flush=True)


if __name__=='__main__':
    main()
