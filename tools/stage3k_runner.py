"""Installed startup/save/reopen harness, using only retained offline dependencies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(bundle, blender, previous, base):
    sys.path.insert(0,str(bundle))
    from support import load, sha, verify
    manifest = verify(bundle)
    verify(previous,manifest['previous_manifest_sha256'])
    verify(base,manifest['base_manifest_sha256'])
    candidates = (previous.parent/'Jobs').glob('j-*') if os.name=='nt' else (previous/'Beta Release Testing').glob('j-*')
    selected = None
    for path in sorted(candidates,key=lambda p:p.stat().st_mtime,reverse=True):
        try:
            row=json.loads((path/'receipt.json').read_text())
            if row['passed'] and 'reopen' in row['phases'] and row['manifest_sha256']==manifest['previous_manifest_sha256']:
                selected=row; break
        except (OSError,KeyError,ValueError):
            pass
    assert selected, 'Keep the passing Stage 3J job.'
    old = Path(selected['job']).resolve(strict=True)
    site = Path(selected['site']).resolve(strict=True)  # Read-only preservation snapshot. Never supplied to Blender.
    output = bundle.parent/'Jobs' if os.name=='nt' else bundle/'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job=Path(tempfile.mkdtemp(prefix='k-',dir=output)).resolve()
    profile=load('profile',bundle/'extension_source/launch_profile.py')
    helper=load('preservation',bundle/'preservation.py')
    env=profile.environment(job/'p')
    env.update(FRELLED_H_JOB=str(job),FRELLED_H_BUNDLE=str(bundle),FRELLED_J_JOB=str(job),FRELLED_J_BUNDLE=str(bundle))
    prefs=helper.snapshot(helper.normal_preferences())
    prefix=blender.parent/'5.2/python'
    metadata=lambda:[p for root in (site,prefix/'Lib/site-packages',prefix/'lib/python3.13/site-packages')
        for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in root.glob(pattern)]
    before=helper.snapshot(metadata())
    report=dict(passed=False,job=str(job),previous_job=str(old),manifest_sha256=sha(bundle/'manifest.json'),phases={},site=str(site))
    print('New isolated job:\n'+str(job),flush=True)
    def invoke(name,args):
        with (job/(name+'.log')).open('w',encoding='utf-8') as log:
            p=subprocess.run([str(blender),'--background','--enable-autoexec','--python-exit-code','1',*args],
                env=env,cwd=job,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        assert p.returncode==0, name+' failed. See log.'
    try:
        staging=job/'src'; shutil.copytree(bundle/'extension_source',staging)
        wheels=staging/'wheels'; wheels.mkdir()
        for row in manifest['packages'].values():
            source=base/'wheels'/row['filename']
            assert sha(source)==row['sha256']
            shutil.copyfile(source,wheels/source.name)
        manifest_path=staging/'blender_manifest.toml'
        content=manifest_path.read_text(encoding='utf-8')
        manifest_path.write_text(content.replace('[permissions]','wheels = '+json.dumps(['./wheels/'+r['filename'] for r in manifest['packages'].values()])+'\n[permissions]'),encoding='utf-8')
        wrapper=staging/'__init__.py'
        wrapper_source=wrapper.read_text(encoding='utf-8')
        wrapper.write_text(wrapper_source+'\nSTAGE3K_BUILD = "baseline"\n',encoding='utf-8')
        invoke('template',['--python',str(bundle/'template.py'),'--',str(bundle/'extension_source/FRELLED_v6.0.0_dev.blend'),str(staging/'FRELLED_v6.0.0_dev.blend')])
        packages=job/'packages';packages.mkdir()
        longest=job/'p/resources/extensions/frelled_h/frelled_stage3h/viewer/display_animation_worker.py'
        report['longest_expected_path']=len(str(longest))
        if os.name=='nt': assert len(str(longest))<240
        invoke('build',['--command','extension','build','--source-dir',str(staging),'--output-dir',str(packages)])
        archive=next(packages.glob('*.zip'))
        invoke('validate',['--command','extension','validate',str(archive)])
        invoke('setup',['--python',str(bundle/'checks.py'),'--','setup'])
        invoke('install',['--command','extension','install-file','-r','frelled_h','-e',str(archive)])
        installation=job/'p/resources/extensions/frelled_h/frelled_stage3h'
        configured=load('installed_profile',installation/'launch_profile.py')
        configured.choose_workspace(job/'p',str(job/'w'))
        startup=job/'p/resources/scripts/startup';startup.mkdir(parents=True,exist_ok=True)
        probe=startup/'stage3k_probe.py'
        probe.write_text('import importlib.util\ndef register():\n'
            +'    s=importlib.util.spec_from_file_location("stage3i_observer",'+repr(str(bundle/'observer.py'))+')\n'
            +'    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.register('+repr(str(job/'context.json'))+')\n'
            +'def unregister():\n    pass\n',encoding='utf-8')
        module='bl_ext.frelled_h.frelled_stage3h'
        python=blender.parent/'5.2/python/bin'/('python.exe' if os.name=='nt' else 'python3.13')
        protected=None
        for label in ('first','updated','reinstalled'):
            phase='first' if label=='first' else 'reopen'
            if label!='first':
                probe.rename(probe.with_suffix('.disabled'))
                if label=='updated':
                    wrapper.write_text(wrapper_source+'\nSTAGE3K_BUILD = "updated"\n',encoding='utf-8')
                    manifest_path.write_text(manifest_path.read_text(encoding='utf-8').replace('version = "0.0.1"','version = "0.0.2"'),encoding='utf-8')
                    update_packages=job/'updated-packages';update_packages.mkdir()
                    invoke('build-update',['--command','extension','build','--source-dir',str(staging),'--output-dir',str(update_packages)])
                    updated_archive=next(update_packages.glob('*.zip'))
                    invoke('validate-update',['--command','extension','validate',str(updated_archive)])
                    invoke('update',['--command','extension','install-file','-r','frelled_h','-e',str(updated_archive)])
                else:
                    invoke('remove',['--command','extension','remove','frelled_h.frelled_stage3h'])
                    invoke('removed',['--python',str(bundle/'managed_checks.py'),'--','removed'])
                    removed=json.loads((job/'removed.json').read_text());report['phases']['removed']=removed
                    assert removed['passed'],removed
                    invoke('reinstall',['--command','extension','install-file','-r','frelled_h','-e',str(updated_archive)])
                assert all(sha(Path(p))==digest for p,digest in protected.items()), 'Project/profile content changed during '+label
                probe.with_suffix('.disabled').rename(probe)
            c=dict(job=str(job),installation=str(installation),profile=str(job/'p'),module=module,phase=phase,
                packages=manifest['packages'],bundle=str(bundle),label=label,build='baseline' if label=='first' else 'updated')
            (job/'context.json').write_text(json.dumps(c),encoding='ascii')
            command=[str(python),'-I','-B',str(installation/'launch_profile.py'),'--blender',str(blender),
                '--profile',str(job/'p'),'--extension-module',module]
            if phase=='reopen':
                launcher=Path(report['phases']['first']['launcher'])
                command='cmd.exe /d /s /c ""'+str(launcher)+'""' if os.name=='nt' else ['sh',str(launcher)]
            # The source profile deliberately strips inherited FRELLED_* values.
            # Observation and dependency setup therefore live in this test profile.
            sys.path.insert(0,str(bundle/'extension_source/viewer'))
            from process_tree import ProcessTree
            tree=ProcessTree(8)
            with (job/(label+'.log')).open('w',encoding='utf-8') as log:
                try:
                    process=tree.start([str(python),'-I','-B',str(bundle/'RUN_UPDATE_TEST.py'),'--launch',json.dumps(command)],log,env=env)
                    code=process.wait(timeout=90)
                    tree.stop()
                    empty=tree.counts()[0]==0
                finally:
                    tree.close()
            row=json.loads((job/(label+'.json')).read_text())
            row.update(exit_code=code,tree_empty=empty)
            report['phases'][label]=row
            assert row['passed'] and code==0 and empty,row
            if label=='first':
                protected={str(p):sha(p) for p in (Path(row['target']),Path(row['launcher']),job/'p/workspace.json',job/'w/Work/keep.txt')}
            else:
                row['checks']['project and profile bytes retained']=all(sha(Path(p))==digest for p,digest in protected.items())
                assert row['checks']['project and profile bytes retained']
        report['protected_files']=protected
        report['installed_version_after_reinstall']='0.0.2'
        probe.rename(probe.with_suffix('.disabled'))
    except Exception as exc:
        report['error']=type(exc).__name__+': '+str(exc)
    finally:
        report['normal_preferences_unchanged']=prefs==helper.snapshot(helper.normal_preferences())
        report['checked_metadata_unchanged']=before==helper.snapshot(metadata())
        report['checked_metadata_files']=len(before)
        try:
            verify(bundle,report['manifest_sha256']);verify(previous,manifest['previous_manifest_sha256']);verify(base,manifest['base_manifest_sha256'])
            report['bundles_unchanged']=True
        except Exception:
            report['bundles_unchanged']=False
    report['passed']=not report.get('error') and all(report[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
    (job/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='ascii')
    text='FRELLED STAGE 3K UPDATE AND REINSTALL REPORT\n\n'+json.dumps(report,indent=2)
    for path in sorted(job.glob('*.log')): text+='\n\nLOG: '+path.name+'\n\n'+path.read_text(encoding='utf-8',errors='replace')
    destination=job/(('WINDOWS' if os.name=='nt' else 'LINUX')+'_STAGE3K_UPDATE_REPORT.txt')
    destination.write_bytes(text.encode('ascii',errors='backslashreplace'))
    print('Report to return:\n'+str(destination),flush=True)
    print('Passed.' if report['passed'] else report.get('error','Preservation check failed.'))
    return 0 if report['passed'] else 1


if __name__=='__main__':
    if '--launch' in sys.argv:
        bundle=Path(__file__).resolve().parent
        sys.path.insert(0,str(bundle/'extension_source/viewer'))
        from worker_bootstrap import wait_for_start
        if '--contained' in sys.argv and not wait_for_start():
            raise RuntimeError('Missing ownership handshake')
        raise SystemExit(subprocess.call(json.loads(sys.argv[sys.argv.index('--launch')+1])))
    if len(sys.argv) not in (2,3,4): raise SystemExit('Usage: python3 RUN_UPDATE_TEST.py BLENDER [Stage3J folder [Stage3C folder]]')
    blender=Path(sys.argv[1]).expanduser().resolve(strict=True)
    python=blender.parent/'5.2/python/bin'/('python.exe' if os.name=='nt' else 'python3.13')
    if Path(sys.executable).resolve()!=python.resolve(strict=True):
        raise SystemExit(subprocess.call([str(python),'-I','-B',str(Path(__file__).resolve()),*sys.argv[1:]]))
    bundle=Path(__file__).resolve().parent
    previous=Path(sys.argv[2]).expanduser() if len(sys.argv)>=3 else bundle.parent/'FRELLED_Linux_Stage3J_Managed_r1'
    base=Path(sys.argv[3]).expanduser() if len(sys.argv)==4 else bundle.parent/'FRELLED_Linux_Stage3C'
    raise SystemExit(run(bundle,blender,previous.resolve(strict=True),base.resolve(strict=True)))
