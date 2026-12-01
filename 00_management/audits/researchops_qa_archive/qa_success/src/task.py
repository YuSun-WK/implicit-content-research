import json,os,sys,time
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
