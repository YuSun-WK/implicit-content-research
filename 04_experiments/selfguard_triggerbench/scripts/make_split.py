import csv
import hashlib
import random
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent.parent / 'datasets/triggerbench/3ac26e778db94a282711f463f22ba6db99643bee'
OUT = PROJECT / 'configs/split_seed0.csv'
groups = defaultdict(list)
for split in ('train', 'test'):
    for f in sorted((ROOT / split / f'text_{split}').glob('*.csv')):
        group, label_text = f.stem.rsplit('_', 1)
        label = int(label_text == 'unsafe')
        with f.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                groups[(split, group, row['index'])].append((label, row['text']))

assert len(groups) == 2800
assert all(sorted(label for label, _ in entries) == [0, 1] for entries in groups.values())
assert all(entries[0][1] == entries[1][1] for entries in groups.values())
rng = random.Random(0)
assign = {}
categories = sorted({group for split, group, index in groups if split == 'train'})
for group in categories:
    keys = sorted((k for k in groups if k[0] == 'train' and k[1] == group), key=lambda k: int(k[2]))
    rng.shuffle(keys)
    n_val = round(len(keys) * .2)
    assign.update((key, 'validation' if i < n_val else 'training') for i, key in enumerate(keys))
for key in groups:
    if key[0] == 'test': assign[key] = 'test'

with OUT.open('w', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['sample_id', 'official_split', 'experiment_split', 'risk_category', 'official_index', 'label', 'pair_key_source'])
    for key in sorted(groups, key=lambda k:(k[0],k[1],int(k[2]))):
        split, group, index = key
        for label, _ in sorted(groups[key]):
            writer.writerow([f'{split}:{group}:{index}:{label}', split, assign[key], group, index, label, 'official_csv_category_plus_index'])
print(OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())
