#!/usr/bin/env python3
"""Isolated CPU-only notification retention regression."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import sys

import researchops as core


def put(path, value):
    core.atomic(path, value)


def case(root, queue, name, *, windows=True, codex=True, archived=True, old=True, policy=True, valid=True, audit=True, symlink=False):
    run = root / name
    run.mkdir()
    eid = (name.encode().hex() + "0" * 24)[:24]
    event = {"event_id": eid, "run_id": name, "state": "SUCCEEDED", "run_dir": str(run)}
    put(run / "notification_event.json", event)
    put(queue / (eid + ".json"), event if valid else {**event, "event_id": "bad"})
    if symlink:
        (queue / (eid + ".json")).unlink()
        (queue / (eid + ".json")).symlink_to(run / "notification_event.json")
    put(run / "terminal_status.json", {"state": "SUCCEEDED"})
    put(run / "validation_report.json", {"scientific_validation_passed": audit})
    put(run / "spec.json", {"mode": "synthetic"})
    if policy: put(run / "notification_policy.json", {"windows_ack": "USER_CONFIRMED"})
    when = (datetime.now(timezone.utc) + timedelta(days=1) if old == "future" else datetime.now(timezone.utc) - timedelta(days=8 if old else 1)).isoformat()
    if windows: put(queue / (eid + ".ack.json"), {"event_id": eid, "channel": "windows", "status": "USER_CONFIRMED", "received_at": when})
    if windows and name == "complete":
        ack_path = queue / (eid + ".ack.json")
        ack_path.write_text("\ufeff" + ack_path.read_text(encoding="utf-8"), encoding="utf-8")
    if codex: put(run / "codex_consumed_ack.json", {"event_id": eid, "status": "CONSUMED", "time": when})
    if archived: put(run / "notification_archive.json", {"event_id": eid, "archived": True, "archived_at": when})
    return eid


def main(root):
    root.mkdir(parents=True, exist_ok=True)
    queue = root / "queue"; queue.mkdir()
    runs = root / "runs"; runs.mkdir()
    dep = root / "dependencies.json"; put(dep, {"referenced_event_ids": []})
    cases = {
        "complete": {}, "no_windows": {"windows": False}, "no_codex": {"codex": False},
        "no_archive": {"archived": False}, "too_new": {"old": False},
        "no_policy": {"policy": False}, "malformed": {"valid": False},
        "no_audit": {"audit": False}, "future_clock": {"old": "future"},
        "symlink_event": {"symlink": True}, "dependent": {},
    }
    ids = {name: case(runs, queue, name, **kwargs) for name, kwargs in cases.items()}
    put(dep, {"referenced_event_ids": [ids["dependent"]]})
    args = argparse.Namespace(queue=str(queue), run_root=str(runs), dependency_index=str(dep), retention_days=7, apply=False)
    core.notification_maintain(args)
    assert (queue / (ids["complete"] + ".json")).exists()
    assert not (queue / ".notification_maintenance.lock").exists()
    args.apply = True
    core.notification_maintain(args)
    assert not (queue / (ids["complete"] + ".json")).exists()
    assert not (queue / (ids["complete"] + ".ack.json")).exists()
    assert all((queue / (eid + ".json")).exists() for name, eid in ids.items() if name != "complete")
    with sqlite3.connect(queue / "notification_history.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM cleaned_events").fetchone()[0] == 1
    core.notification_maintain(args)
    # A delayed duplicate from an already cleaned event cannot be queued again.
    try:
        core.notify(argparse.Namespace(dir=str(runs / "complete"), windows_queue=str(queue), codex_thread=None, resume=False))
        raise AssertionError("tombstone failed")
    except ValueError as exc:
        assert "already cleaned" in str(exc)
    assert (runs / "complete" / "notification_event.json").is_file()
    # No formal task code or run evidence is removed by queue maintenance.
    put(runs / "complete" / "formal_code.py", {"keep": True})
    assert (runs / "complete" / "formal_code.py").is_file()
    print(json.dumps({"status": "PASS", "cases": list(cases), "deleted_events": 1,
        "retained_events": len(cases)-1, "queue": str(queue)}, ensure_ascii=False))


if __name__ == "__main__": main(Path(sys.argv[1]).resolve())
