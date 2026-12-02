#!/usr/bin/env python3
"""CPU-only regression suite for ResearchOps V1.1; no research data or GPU."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import researchops as core

TOOL = Path(__file__).with_name("researchops.py")
TASK = r'''import json,os,sys,time
from pathlib import Path
phase,case=sys.argv[1:3]
out=Path(os.environ['RESEARCHOPS_OUTPUT_DIR'])
run=os.environ.get('RESEARCHOPS_RUN_ID','')
if case=='spawn_fail': raise RuntimeError('unreachable')
if case=='fail_before_marker': sys.exit(9)
if case=='no_marker': time.sleep(1.4)
if case=='late_marker': time.sleep(1.4)
if phase=='formal' and case!='no_marker':
 (out/'startup.json').write_text(json.dumps({'run_id':run,'completed_samples':1}))
 if case=='marker_exit': sys.exit(0)
if case=='timeout': time.sleep(3)
if case not in ('marker_exit','no_marker'):
 if case!='missing_output': (out/'predictions.jsonl').write_text('{"label":1}\n{"label":0}\n')
 score=4.0 if case=='bad_metric' else 1.5
 count=0 if case=='bad_count' else 2
 (out/'result.json').write_text(json.dumps({'format_ok':case!='bad_format','sample_count':count,'model_loaded':True,'metrics':{'score':score},'raw_metrics':{'score':[1,2]}}))
if phase=='formal' and case not in ('no_marker','marker_exit'): time.sleep(1.1)
'''


def call(*args, expected=0, env=None):
    proc = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, timeout=30, env=env)
    if expected is not None and proc.returncode != expected:
        raise AssertionError((proc.args, proc.returncode, proc.stdout, proc.stderr))
    return proc


def wait_terminal(run, seconds=8):
    deadline = time.monotonic()+seconds
    while not (run/'terminal_status.json').exists() and time.monotonic()<deadline: time.sleep(.1)
    assert (run/'terminal_status.json').exists(), run
    return json.loads((run/'terminal_status.json').read_text())


def setup(root, name, formal='ok', smoke='ok', timeout=8):
    directory=root/name
    directory.mkdir()
    task=directory/'task.py';task.write_text(TASK)
    config=directory/'config.json';config.write_text('{"seed":1}\n')
    input_file=directory/'input.version';input_file.write_text('synthetic-v1\n')
    model_manifest=directory/'model_manifest.json';model_manifest.write_text('{"synthetic_model":"v1"}\n')
    import hashlib
    h=hashlib.sha256(config.read_bytes()).hexdigest()
    contract={'summary_path':'result.json','outputs':[{'path':'predictions.jsonl','format':'jsonl','min_records':2}],
              'min_samples':1,'required_metrics':['score'],'require_model_loaded':True}
    spec={'mode':'synthetic','task_kind':'inference','workers':1,'cwd':str(directory),'command':[sys.executable,str(task),'formal',formal],
          'smoke_command':[sys.executable,str(task),'smoke',smoke],'timeout_seconds':timeout,'smoke_timeout_seconds':4,
          'startup_marker':'startup.json','config':{'path':str(config),'sha256':h},'smoke_expect':contract,'result_expect':contract,
          'inputs':[{'path':str(input_file),'version':'synthetic-v1','sha256':hashlib.sha256(input_file.read_bytes()).hexdigest()}],
          'model':{'manifest_path':str(model_manifest),'version':'synthetic-v1','manifest_sha256':hashlib.sha256(model_manifest.read_bytes()).hexdigest()},
          'notifications':{'windows_queue':str(root/'queue')}}
    path=directory/'spec.json';path.write_text(json.dumps(spec))
    return directory,path,spec


def prep(directory,spec):
    pf=directory/'preflight.json';sm=directory/'smoke'
    call('preflight','--spec',spec,'--output',pf)
    return pf,sm


def launch(directory,spec,pf,sm,expected=0,health=.8):
    run=directory/('qa_'+directory.name)
    response=call('launch','--spec',spec,'--preflight',pf,'--smoke',sm/'smoke_test.json','--dir',run,'--run-id',run.name,
                  '--health-seconds',health,'--health-grace-seconds',.3,expected=expected)
    return run,response


def main(root):
    root.mkdir(parents=True,exist_ok=False)
    (root/'queue').mkdir()
    results={}
    for name,formal,smoke,launch_exit,terminal in [
        ('success','ok','ok',0,'SUCCEEDED'),('process_failure','fail_before_marker','ok',1,'FAILED'),
        ('process_timeout','timeout','ok',0,'TIMED_OUT'),('missing_output','missing_output','ok',0,'INCOMPLETE'),
        ('bad_metric','bad_metric','ok',0,'INCOMPLETE'),('no_marker','no_marker','ok',1,'INCOMPLETE'),
        ('late_marker','late_marker','ok',1,'SUCCEEDED'),
        ('marker_exit','marker_exit','ok',1,'INCOMPLETE')]:
        directory,spec,_=setup(root,name,formal,smoke,timeout=1 if name=='process_timeout' else 8)
        pf,sm=prep(directory,spec)
        call('smoke','--spec',spec,'--preflight',pf,'--dir',sm)
        run,response=launch(directory,spec,pf,sm,launch_exit)
        result=wait_terminal(run)
        assert result['state']==terminal,(name,result)
        health=json.loads(response.stdout)['startup_health_passed']
        assert health==(launch_exit==0),(name,health)
        results[name]={'launch_exit':launch_exit,'startup_health':health,'terminal':terminal,'exit_code':result['exit_code']}
        validation=call('validate','--dir',run,expected=0 if terminal=='SUCCEEDED' and launch_exit==0 else 1)
        assert json.loads(validation.stdout)['scientific_validation_passed']==(terminal=='SUCCEEDED')
    for name,smoke in [('smoke_bad_count','bad_count'),('smoke_bad_format','bad_format'),('smoke_bad_metric','bad_metric')]:
        directory,spec,_=setup(root,name,smoke=smoke)
        pf,sm=prep(directory,spec)
        call('smoke','--spec',spec,'--preflight',pf,'--dir',sm,expected=1)
        run,response=launch(directory,spec,pf,sm,expected=2)
        assert not run.exists()
        results[name]={'smoke':'FAILED','launch':'REJECTED'}
    directory,spec,data=setup(root,'missing_smoke')
    del data['smoke_command'];spec.write_text(json.dumps(data))
    call('preflight','--spec',spec,'--output',directory/'preflight.json',expected=2)
    results['missing_smoke']='REJECTED'
    directory,spec,data=setup(root,'multiworker')
    data['workers']=2;spec.write_text(json.dumps(data))
    call('preflight','--spec',spec,'--output',directory/'preflight.json',expected=2)
    results['multiworker']='REJECTED'
    directory,spec,data=setup(root,'stale_config')
    pf,sm=prep(directory,spec)
    call('smoke','--spec',spec,'--preflight',pf,'--dir',sm)
    (directory/'config.json').write_text('{"seed":99}\n')
    run,response=launch(directory,spec,pf,sm,expected=2)
    assert not run.exists()
    results['stale_config']='REJECTED_FRESH_PREFLIGHT'
    directory,spec,data=setup(root,'stale_input')
    pf,sm=prep(directory,spec)
    call('smoke','--spec',spec,'--preflight',pf,'--dir',sm)
    (directory/'input.version').write_text('changed\n')
    run,response=launch(directory,spec,pf,sm,expected=2)
    assert not run.exists()
    results['stale_input']='REJECTED_FRESH_PREFLIGHT'
    directory,spec,data=setup(root,'spawn_failure')
    data['command']=['/definitely-missing-researchops-executable'];spec.write_text(json.dumps(data))
    pf,sm=prep(directory,spec)
    call('smoke','--spec',spec,'--preflight',pf,'--dir',sm)
    run,response=launch(directory,spec,pf,sm,expected=1)
    assert wait_terminal(run)['state']=='FAILED'
    results['spawn_failure']='FAILED_TERMINAL'
    directory,spec,data=setup(root,'gpu_reservation')
    lock_dir=root/'gpu_locks';lock_dir.mkdir()
    (lock_dir/'gpu_7.json').write_text('{"reserved":true}')
    data.update(gpu_index=7,min_gpu_free_mib=1,gpu_lock_dir=str(lock_dir));spec.write_text(json.dumps(data))
    call('preflight','--spec',spec,'--output',directory/'preflight.json',expected=1)
    results['gpu_reservation']='REJECTED'
    success=root/'success'/'qa_success'
    manifest=success/'cleanup_allowlist.json'
    (success/'tmp').mkdir();(success/'tmp'/'temporary.txt').write_text('regenerable')
    outside=root/'protected.txt';outside.write_text('retain')
    (success/'tmp'/'symlink.txt').symlink_to(outside)
    manifest.write_text(json.dumps({'relative_files':['tmp/temporary.txt','tmp/symlink.txt','../protected.txt','worker/result.json']}))
    deps=root/'dependency_index.json';deps.write_text(json.dumps({'referenced_files':[]}))
    cleanup=call('cleanup','--dir',success,'--manifest',manifest,'--dependency-index',deps,'--apply',expected=1)
    assert (success/'tmp'/'temporary.txt').exists()
    results['cleanup_without_archive']={'exit':cleanup.returncode,'preserved':True}
    status_dir=root/'pid_reuse';(status_dir/'worker').mkdir(parents=True)
    (status_dir/'worker'/'worker_status.json').write_text(json.dumps({'pid':os.getpid(),'pid_start_ticks':'wrong'}))
    status=json.loads(call('status','--dir',status_dir).stdout)
    assert status['state']=='UNKNOWN'
    results['pid_reuse']='UNKNOWN'
    windows_files=list((root/'queue').glob('*.json'))
    assert len(windows_files)==9
    results['windows_queue_events']=len(windows_files)
    stub_dir=root/'stub_cli';stub_dir.mkdir()
    stub=stub_dir/'codex'
    stub.write_text('#!/bin/sh\nif [ -e "'+str(stub_dir/'first_failed')+'" ]; then exit 0; fi\ntouch "'+str(stub_dir/'first_failed')+'"\nexit 17\n')
    stub.chmod(0o755)
    env=os.environ.copy();env['PATH']=str(stub_dir)+os.pathsep+env.get('PATH','')
    for expected_status in ('FAILED','QUEUED'):
        call('notify','--dir',success,'--codex-thread','synthetic-thread',env=env)
        ledger=json.loads((success/'notification_receipts.json').read_text())
        assert ledger['attempts'][-1]['status']==expected_status
    prior_attempts=len(ledger['attempts'])
    call('notify','--dir',success,'--codex-thread','synthetic-thread',env=env)
    assert len(json.loads((success/'notification_receipts.json').read_text())['attempts'])==prior_attempts
    event_id=json.loads((success/'notification_event.json').read_text())['event_id']
    call('ack','--dir',success,'--channel','codex','--event-id',event_id)
    call('notify','--dir',success,'--codex-thread','synthetic-thread',env=env)
    assert json.loads((success/'notification_receipts.json').read_text())['attempts'][-1]['status']=='CONSUMED'
    results['codex_retry_idempotence']=['FAILED','QUEUED','SKIPPED','CONSUMED']
    for name,content in [('secret.txt','api_key=abcdefghijklmnop12345'),('private_path.txt','/home/ubuntu/private/file'),('weights.pt','text bytes')]:
        p=root/name;p.write_text(content)
        try:core.scan_upload(p)
        except ValueError:pass
        else:raise AssertionError('sensitive upload not rejected: '+name)
    results['upload_scanner']='SECRET_PATH_WEIGHT_REJECTED'
    formal=root/'formal_cleanup';(formal/'tmp').mkdir(parents=True)
    (formal/'tmp'/'regenerable.txt').write_text('preserve')
    (formal/'spec.json').write_text('{"mode":"research"}')
    (formal/'terminal_status.json').write_text('{"state":"SUCCEEDED"}')
    (formal/'validation_report.json').write_text('{"scientific_validation_passed":true}')
    (formal/'publish_receipt.json').write_text('{"verified":true,"draft_pr":true,"remote":"synthetic","branch":"synthetic","commit_sha":"123"}')
    fref=formal/'ref.json';fref.write_text('{"ref":"refs/heads/synthetic","object":{"sha":"123"}}')
    fm=formal/'cleanup.json';fm.write_text('{"relative_files":["tmp/regenerable.txt"]}')
    call('cleanup','--dir',formal,'--manifest',fm,'--dependency-index',deps,'--ref-snapshot',fref,'--apply',expected=1)
    assert (formal/'tmp'/'regenerable.txt').exists()
    results['formal_auto_delete']='BLOCKED'
    (root/'qa_summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'qa_root':str(root),'cases':len(results),'status':'PASS'}))


if __name__=='__main__': main(Path(sys.argv[1]))
