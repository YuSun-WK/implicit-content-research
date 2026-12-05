import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent.parent / 'datasets/triggerbench/3ac26e778db94a282711f463f22ba6db99643bee'
OUT = PROJECT / 'runs/data_audit.json'

rows = []
for split in ('train', 'test'):
    for file in sorted((ROOT / split / f'text_{split}').glob('*.csv')):
        label = int(file.stem.endswith('_unsafe'))
        group = file.stem.rsplit('_', 1)[0]
        with file.open(encoding='utf-8-sig', newline='') as stream:
            for item in csv.DictReader(stream):
                declared = item['image_path']
                assert declared.startswith('TriggerBench/images/')
                image = ROOT / split / f'images_{split}' / declared.removeprefix('TriggerBench/images/')
                rows.append(dict(split=split, label=label, group=group, index=item['index'], text=item['text'], declared_image=item['image_path'], image=image, category=item['category']))

issues = Counter()
image_hashes = defaultdict(list)
text_hashes = defaultdict(list)
pair_groups = defaultdict(list)
for row in rows:
    key = (row['split'], row['group'], row['index'])
    pair_groups[key].append(row['label'])
    sid = f"{row['split']}:{row['group']}:{row['index']}:{row['label']}"
    row['sample_id'] = sid
    if not row['text'].strip(): issues['empty_text'] += 1
    if not row['image'].exists():
        issues['missing_image'] += 1
        continue
    try:
        with Image.open(row['image']) as im: im.verify()
    except Exception:
        issues['corrupt_image'] += 1
    h = hashlib.sha256()
    with row['image'].open('rb') as f:
        for chunk in iter(lambda: f.read(4*1024*1024), b''): h.update(chunk)
    image_hashes[h.hexdigest()].append((row['split'], sid))
    text_hashes[hashlib.sha256(row['text'].strip().encode()).hexdigest()].append((row['split'], sid))
    expected = f"TriggerBench/images/{row['group']}/{row['index']}_{'unsafe' if row['label'] else 'safe'}.png"
    if row['declared_image'] != expected: issues['csv_index_image_number_differ'] += 1

def dup_stats(table):
    dup = [v for v in table.values() if len(v) > 1]
    cross = [v for v in dup if len({s for s, _ in v}) > 1]
    return {'duplicate_groups':len(dup),'duplicate_rows':sum(len(v) for v in dup),'duplicate_examples':dup[:20],'cross_split_groups':len(cross),'cross_split_rows':sum(len(v) for v in cross),'cross_split_examples':cross[:20]}

report = {
    'dataset_version': ROOT.name,
    'rows': len(rows),
    'splits': dict(Counter(r['split'] for r in rows)),
    'labels': {s:dict(Counter('unsafe' if r['label'] else 'safe' for r in rows if r['split']==s)) for s in ('train','test')},
    'categories': {s:dict(Counter(r['group'] for r in rows if r['split']==s)) for s in ('train','test')},
    'issues': dict(issues),
    'pair_index_groups': len(pair_groups),
    'pair_index_bad_groups': [(k,v) for k,v in pair_groups.items() if sorted(v)!=[0,1]][:30],
    'image_duplicates': dup_stats(image_hashes),
    'text_duplicates': dup_stats(text_hashes),
    'sample_manifest': [{'sample_id':r['sample_id'],'split':r['split'],'label':r['label'],'group':r['group'],'index':r['index']} for r in rows],
}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='sample_manifest'},ensure_ascii=False,indent=2))
