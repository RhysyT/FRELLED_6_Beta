"""Offline installed-feature closeout. No repeat of the earlier lifecycle suite."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(bundle, blender, previous, base):
    sys.path.insert(0, str(bundle))
    from support import load, sha, verify
    manifest = verify(bundle)
    verify(previous, manifest['previous_manifest_sha256'])
    verify(base, manifest['base_manifest_sha256'])
    root = bundle.parents[1] if os.name=='nt' else bundle/'Beta Release Testing'
    root.mkdir(exist_ok=True)
    assert not root.resolve().is_relative_to(blender.parent)
    job = Path(tempfile.mkdtemp(prefix='m-', dir=root)).resolve()
    profile = load('profile', bundle/'extension_source/launch_profile.py')
    helper = load('preservation', bundle/'preservation.py')
    env = profile.environment(job/'p')
    env.update(FRELLED_H_JOB=str(job), FRELLED_H_BUNDLE=str(bundle))
    prefs = helper.snapshot(helper.normal_preferences())
    metadata = [p for folder in (blender.parent/'5.2/python/Lib/site-packages',
                                blender.parent/'5.2/python/lib/python3.13/site-packages')
                for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in folder.glob(pattern)]
    # The established Blender is read-only too, when this runner is used locally.
    established = root.parent/'blender-5.2.1-windows-x64/5.2/python/Lib/site-packages'
    metadata += [p for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in established.glob(pattern)]
    before = helper.snapshot(metadata)
    report = dict(passed=False, job=str(job), manifest_sha256=sha(bundle/'manifest.json'), phases={})
    print('New isolated job:\n'+str(job), flush=True)
    def invoke(name, args, timeout=120, background=True):
        with (job/(name+'.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run([str(blender),*(['--background'] if background else []),'--enable-autoexec',
                '--python-exit-code','1',*args], env=env, cwd=job, stdout=log,
                stderr=subprocess.STDOUT, timeout=timeout)
        assert result.returncode==0, name+' failed. See '+str(job/(name+'.log'))
    try:
        # Account for generated hashes/run IDs before any Windows science output.
        expected = job/'w/Work/Jobs/display-animation'/('a'*32)/'transient'/('images-'+'a'*32)/'XY'/('channel_000001.png')
        report['longest_expected_science_path'] = len(str(expected))
        if os.name=='nt':
            assert len(str(expected))<240, expected
        staging = job/'src'
        shutil.copytree(bundle/'extension_source', staging)
        (staging/'dependency_pins.json').write_text(json.dumps({k:v['version'] for k,v in manifest['packages'].items()}), encoding='ascii')
        (staging/'wheels').mkdir()
        for row in manifest['packages'].values():
            wheel = base/'wheels'/row['filename']
            assert sha(wheel)==row['sha256']
            shutil.copyfile(wheel, staging/'wheels'/wheel.name)
        path = staging/'blender_manifest.toml'
        content = path.read_text()
        path.write_text(content.replace('[permissions]', 'wheels = '+json.dumps(['./wheels/'+r['filename'] for r in manifest['packages'].values()])+'\n[permissions]'), encoding='utf-8')
        invoke('template', ['--python',str(bundle/'template.py'),'--',str(bundle/'extension_source/FRELLED_v6.0.0_dev.blend'),str(staging/'FRELLED_v6.0.0_dev.blend')])
        packages=job/'packages'; packages.mkdir()
        invoke('build', ['--command','extension','build','--source-dir',str(staging),'--output-dir',str(packages)])
        archive=next(packages.glob('*.zip'))
        invoke('validate', ['--command','extension','validate',str(archive)])
        invoke('setup', ['--python',str(bundle/'checks.py'),'--','setup'])
        invoke('install', ['--command','extension','install-file','-r','frelled_h','-e',str(archive)])
        installation=job/'p/resources/extensions/frelled_h/frelled_stage3h'
        configured=load('installed_profile',installation/'launch_profile.py')
        configured.choose_workspace(job/'p',str(job/'w'))
        # Failure tests and successful science startup use separate processes.
        invoke('recovery', ['--python',str(bundle/'recovery.py')])
        report['phases']['recovery']=json.loads((job/'recovery.json').read_text())
        assert report['phases']['recovery']['passed']
        invoke('recovery-gui', ['--python',str(bundle/'recovery.py')], background=False)
        report['phases']['recovery-gui']=json.loads((job/'recovery-gui.json').read_text())
        assert report['phases']['recovery-gui']['passed']
        startup=job/'p/resources/scripts/startup'; startup.mkdir(parents=True,exist_ok=True)
        (startup/'stage3m_probe.py').write_text('import importlib.util\ndef register():\n'
            +'    s=importlib.util.spec_from_file_location("stage3m_observer",'+repr(str(bundle/'observer.py'))+')\n'
            +'    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.register('+repr(str(job/'context.json'))+')\n'
            +'def unregister():\n    pass\n', encoding='utf-8')
        python=blender.parent/'5.2/python/bin'/('python.exe' if os.name=='nt' else 'python3.13')
        sys.path.insert(0,str(bundle/'extension_source/viewer'))
        from process_tree import ProcessTree
        for phase in ('first','refusal','reopen'):
            (job/'context.json').write_text(json.dumps(dict(job=str(job),installation=str(installation),
                module='bl_ext.frelled_h.frelled_stage3h',phase=phase)),encoding='ascii')
            command=[str(python),'-I','-B',str(installation/'launch_profile.py'),'--blender',str(blender),
                '--profile',str(job/'p'),'--extension-module','bl_ext.frelled_h.frelled_stage3h']
            protected = None
            if phase in ('refusal','reopen'):
                launcher=Path(report['phases']['first']['launcher'])
                command='cmd.exe /d /s /c ""'+str(launcher)+'""' if os.name=='nt' else ['sh',str(launcher)]
                protected={str(path):sha(path) for path in (launcher,Path(report['phases']['first']['target']),job/'p/workspace.json')}
            tree=ProcessTree(max(32,(os.cpu_count() or 4)+16))
            with (job/(phase+'.log')).open('w',encoding='utf-8') as log:
                try:
                    process=tree.start([str(python),'-I','-B',str(bundle/'RUN_CLOSEOUT_TEST.py'),'--launch',json.dumps(command)], log,env=env)
                    code=process.wait(timeout=300)
                    tree.stop()
                    empty=tree.counts()[0]==0
                finally:
                    tree.close()
            row=json.loads((job/(phase+'.json')).read_text())
            row.update(exit_code=code, tree_empty=empty)
            row['checks']['outer owned tree empty']=empty
            receipts=sorted((job/'w/Work/Logs').glob('launch-*.json'),key=lambda p:p.stat().st_mtime)
            launched=json.loads(receipts[-1].read_text())
            row['launch_receipt']=launched
            if protected:
                row['checks']['saved files preserved']=all(sha(Path(path))==digest for path,digest in protected.items())
            if phase=='refusal':
                row['checks']['launcher reports failed activation']=code!=0 and launched['status']=='failed' and 'Stage3M launcher activation failure' in launched['error']
            else:
                row['checks']['launcher reports successful startup']=code==0 and launched['startup']['opened']
            report['phases'][phase]=row
            row['passed']=row['passed'] and all(row['checks'].values())
            assert row['passed'], row
    except Exception:
        import traceback
        report['error']=traceback.format_exc()
    finally:
        report['normal_preferences_unchanged']=prefs==helper.snapshot(helper.normal_preferences())
        report['checked_metadata_unchanged']=before==helper.snapshot(metadata)
        report['checked_metadata_files']=len(before)
        try:
            verify(bundle,report['manifest_sha256']); verify(previous,manifest['previous_manifest_sha256']); verify(base,manifest['base_manifest_sha256'])
            report['bundles_unchanged']=True
        except Exception:
            report['bundles_unchanged']=False
    report['passed']=not report.get('error') and all(report[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
    (job/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='ascii')
    result='FRELLED STAGE 3M CLOSEOUT REPORT\n\n'+json.dumps(report,indent=2)
    for path in sorted(job.glob('*.log')):
        result+='\n\nLOG: '+path.name+'\n\n'+path.read_text(encoding='utf-8',errors='replace')
    for path in sorted((job/'w/Work/Jobs/display-animation').glob('*/worker.log')):
        result+='\n\nANIMATION LOG: '+str(path.relative_to(job))+'\n\n'+path.read_text(encoding='utf-8',errors='replace')
    destination=job/(('WINDOWS' if os.name=='nt' else 'LINUX')+'_STAGE3M_CLOSEOUT_REPORT.txt')
    destination.write_bytes(result.encode('ascii',errors='backslashreplace'))
    print('Report to return:\n'+str(destination),flush=True)
    print('Passed.' if report['passed'] else report.get('error','Preservation failed.'),flush=True)
    return 0 if report['passed'] else 1


if __name__=='__main__':
    bundle=Path(__file__).resolve().parent
    if '--launch' in sys.argv:
        sys.path.insert(0,str(bundle/'extension_source/viewer'))
        from worker_bootstrap import wait_for_start
        if '--contained' in sys.argv and not wait_for_start():
            raise RuntimeError('Missing ownership handshake')
        raise SystemExit(subprocess.call(json.loads(sys.argv[sys.argv.index('--launch')+1])))
    if len(sys.argv) not in (2,3,4):
        raise SystemExit('Usage: python3 RUN_CLOSEOUT_TEST.py BLENDER [Stage3L folder [Stage3C folder]]')
    blender=Path(sys.argv[1]).expanduser().resolve(strict=True)
    python=blender.parent/'5.2/python/bin'/('python.exe' if os.name=='nt' else 'python3.13')
    if Path(sys.executable).resolve()!=python.resolve(strict=True):
        raise SystemExit(subprocess.call([str(python),'-I','-B',str(Path(__file__).resolve()),*sys.argv[1:]]))
    previous=Path(sys.argv[2]).expanduser() if len(sys.argv)>=3 else bundle.parent/'FRELLED_Linux_Stage3L_Preflight_r1'
    base=Path(sys.argv[3]).expanduser() if len(sys.argv)==4 else bundle.parent/'FRELLED_Linux_Stage3C'
    raise SystemExit(run(bundle,blender,previous.resolve(strict=True),base.resolve(strict=True)))
