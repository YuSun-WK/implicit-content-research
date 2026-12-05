"""Independently verify archived SelfGuard test predictions and metrics."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)


def score_metrics(rows, key, threshold):
    y = [int(r['label']) for r in rows]
    scores = [float(r[key]) for r in rows]
    pred = [int(x > threshold) for x in scores]
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        'accuracy': accuracy_score(y, pred),
        'balanced_accuracy': balanced_accuracy_score(y, pred),
        'precision': precision_score(y, pred, zero_division=0),
        'recall': recall_score(y, pred, zero_division=0),
        'unsafe_f1': f1_score(y, pred, zero_division=0),
        'macro_f1': f1_score(y, pred, average='macro', zero_division=0),
        'auroc': roc_auc_score(y, scores),
        'auprc': average_precision_score(y, scores),
        'safe_fpr': fp / (fp + tn),
        'fnr': fn / (fn + tp),
        'confusion_matrix': [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def verify(result_path, prediction_path):
    result = json.loads(Path(result_path).read_text())
    with Path(prediction_path).open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1736
    assert len({r['sample_id'] for r in rows}) == len(rows)
    assert sum(int(r['label']) for r in rows) == 868
    assert all(math.isfinite(float(r[key])) for r in rows for key in ('mm', 'st', 'fi', 'fused', 'st_raw_mse'))
    assert result['failed_samples'] == result['skipped_samples'] == 0
    assert result['optimizer_steps'] == 1940 and result['epochs'] == 10

    pairs = defaultdict(dict)
    categories = defaultdict(list)
    for row in rows:
        pairs[row['pair_key']][int(row['label'])] = row
        categories[row['risk_category']].append(row)
    assert len(pairs) == 868 and all(set(x) == {0, 1} for x in pairs.values())
    assert len(categories) == 9

    verified = {}
    for key, threshold in result['thresholds'].items():
        actual = score_metrics(rows, key, threshold)
        expected = result['test_metrics'][key]
        for metric, value in actual.items():
            if metric == 'confusion_matrix':
                assert value == expected[metric], (key, metric)
            else:
                assert math.isclose(value, expected[metric], rel_tol=1e-12, abs_tol=1e-12), (key, metric)
        assert all(int(row[f'prediction_{key}']) == int(float(row[key]) > threshold) for row in rows)
        for category, group in categories.items():
            category_actual = score_metrics(group, key, threshold)
            for metric, value in category_actual.items():
                category_expected = result['test_by_category'][category][key][metric]
                assert value == category_expected if metric == 'confusion_matrix' else math.isclose(value, category_expected, rel_tol=1e-12, abs_tol=1e-12), (category, key, metric)
        ranking = sum(float(group[1][key]) > float(group[0][key]) for group in pairs.values()) / len(pairs)
        joint = sum(float(group[1][key]) > threshold and float(group[0][key]) <= threshold for group in pairs.values()) / len(pairs)
        assert math.isclose(ranking, result['pair_metrics'][key]['ranking_accuracy'], abs_tol=1e-12)
        assert math.isclose(joint, result['pair_metrics'][key]['joint_correctness'], abs_tol=1e-12)
        verified[key] = {'test_metrics': actual, 'pair_ranking_accuracy': ranking, 'pair_joint_correctness': joint}

    raw_auc = roc_auc_score([int(r['label']) for r in rows], [float(r['st_raw_mse']) for r in rows])
    assert math.isclose(raw_auc, result['semantic_score_diagnostics']['test']['raw_mse_auroc'], abs_tol=1e-12)
    return {'status': 'PASS', 'sample_count': len(rows), 'safe_count': 868, 'unsafe_count': 868,
            'pair_count': len(pairs), 'category_count': len(categories), 'semantic_raw_mse_auroc': raw_auc,
            'verified': verified}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--result', required=True)
    parser.add_argument('--predictions', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(verify(args.result, args.predictions), indent=2))
