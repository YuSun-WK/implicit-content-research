#!/usr/bin/env python3
"""Small, dependency-free ResearchOps runner for approved task specifications."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
        temp = f.name
    os.replace(temp, path)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def spec_check(spec):
    if not isinstance(spec.get("command"), list) or not spec["command"] or not all(isinstance(x, str) for x in spec["command"]):
        raise ValueError("command must be a nonempty string array")
    if not isinstance(spec.get("cwd"), str) or not Path(spec["cwd"]).is_dir():
        raise ValueError("cwd must be an existing directory")
    if not isinstance(spec.get("timeout_seconds"), (int, float)) or spec["timeout_seconds"] <= 0:
        raise ValueError("positive timeout_seconds required")
    if not isinstance(spec.get("expected_outputs", []), list):
        raise ValueError("expected_outputs must be an array")
    for p in spec.get("expected_outputs", []):
        if Path(p).is_absolute() or ".." in Path(p).parts:
            raise ValueError("expected_outputs must be relative to run dir")
    marker = spec.get("startup_marker")
    if marker and (Path(marker).is_absolute() or ".." in Path(marker).parts):
        raise ValueError("startup_marker must be relative to run dir")


def preflight(args):
    spec = read_json(args.spec)
    spec_check(spec)
    cwd = Path(spec["cwd"]).resolve()
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True)
    disk = shutil.disk_usage(cwd)
    evidence = {"time": now(), "spec_sha256": sha(args.spec), "git_sha": git.stdout.strip() if git.returncode == 0 else None,
                "git_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None,
                "cwd": str(cwd), "disk_free_bytes": disk.free, "python": sys.version.split()[0],
                "tmux_available": shutil.which("tmux") is not None,
                "inputs": [], "dependencies": {}, "gpu": None, "status": "PASS"}
    for module in spec.get("dependencies", []):
        found = importlib.util.find_spec(module) is not None
        evidence["dependencies"][module] = found
        if not found:
            evidence["status"] = "FAIL"
    if "gpu_index" in spec:
        query = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.total,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
        rows = []
        if query.returncode == 0:
            for line in query.stdout.splitlines():
                try:
                    index, total, used = (int(x.strip()) for x in line.split(","))
                    rows.append({"index": index, "total_mib": total, "used_mib": used, "free_mib": total - used})
                except ValueError:
                    continue
        evidence["gpu"] = next((x for x in rows if x["index"] == spec["gpu_index"]), None)
        if evidence["gpu"] is None or evidence["gpu"]["free_mib"] < spec.get("min_gpu_free_mib", 0):
            evidence["status"] = "FAIL"
    for item in spec.get("inputs", []):
        p = Path(item["path"])
        ok = p.exists() and (not item.get("sha256") or p.is_file() and sha(p) == item["sha256"])
        evidence["inputs"].append({"path": item["path"], "exists_and_hash_match": ok})
        if not ok:
            evidence["status"] = "FAIL"
    if not evidence["tmux_available"] or disk.free < spec.get("min_disk_free_bytes", 0):
        evidence["status"] = "FAIL"
    write_json(args.output, evidence)
    return 0 if evidence["status"] == "PASS" else 1


def execute(spec, run_dir, label):
    run_dir.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    record = {"state": "RUNNING", "started_at": now(), "command": spec["command"], "cwd": spec["cwd"], "timeout_seconds": spec["timeout_seconds"]}
    write_json(run_dir / f"{label}_status.json", record)
    with open(run_dir / f"{label}.log", "wb") as log:
        proc = subprocess.Popen(spec["command"], cwd=spec["cwd"], stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        record["pid"] = proc.pid
        write_json(run_dir / f"{label}_status.json", record)
        try:
            code = proc.wait(timeout=spec["timeout_seconds"])
            state = "SUCCEEDED" if code == 0 else "FAILED"
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            code, state = proc.returncode, "TIMED_OUT"
        except KeyboardInterrupt:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait()
            code, state = proc.returncode, "INTERRUPTED"
    record.update(state=state, exit_code=code, finished_at=now(), elapsed_seconds=round(time.monotonic() - start, 3))
    write_json(run_dir / f"{label}_status.json", record)
    return record


def smoke(args):
    spec = read_json(args.spec)
    spec_check(spec)
    if read_json(args.preflight)["status"] != "PASS" or read_json(args.preflight)["spec_sha256"] != sha(args.spec):
        raise ValueError("matching successful preflight required")
    smoke_spec = dict(spec)
    smoke_spec["command"] = spec.get("smoke_command", spec["command"])
    smoke_spec["timeout_seconds"] = spec.get("smoke_timeout_seconds", spec["timeout_seconds"])
    result = execute(smoke_spec, Path(args.dir), "smoke")
    write_json(Path(args.dir) / "smoke_test.json", {"status": result["state"], "exit_code": result["exit_code"], "log": "smoke.log", "spec_sha256": sha(args.spec)})
    return 0 if result["state"] == "SUCCEEDED" else 1


def worker(args):
    run_dir = Path(args.dir)
    spec = read_json(run_dir / "spec.json")
    result = execute(spec, run_dir / "worker", "worker")
    validation = validate_dir(run_dir, spec, result)
    state = result["state"] if result["state"] != "SUCCEEDED" else ("SUCCEEDED" if validation["valid"] else "INCOMPLETE")
    terminal = {"state": state, "exit_code": result["exit_code"], "elapsed_seconds": result["elapsed_seconds"], "finished_at": now(), "validation": validation}
    write_json(run_dir / "terminal_status.json", terminal)
    event = {"event_id": hashlib.sha256((str(run_dir.resolve()) + state).encode()).hexdigest()[:24], "run_id": run_dir.name, "state": state, "created_at": now(), "run_dir": str(run_dir.resolve())}
    write_json(run_dir / "notification_event.json", event)
    destinations = spec.get("notifications", {})
    if destinations:
        notify_args = argparse.Namespace(dir=str(run_dir), windows_queue=destinations.get("windows_queue"), codex_thread=destinations.get("codex_thread"))
        notify(notify_args)
    return 0 if state == "SUCCEEDED" else 1


def validate_dir(run_dir, spec, result=None):
    outputs = []
    for relative in spec.get("expected_outputs", []):
        p = run_dir / relative
        ok = p.is_file() and not p.is_symlink() and p.stat().st_size > 0
        outputs.append({"path": relative, "valid": ok, "sha256": sha(p) if ok else None})
    valid = all(x["valid"] for x in outputs) and (result is None or result["exit_code"] == 0)
    report = {"valid": valid, "expected_outputs": outputs, "checked_at": now()}
    write_json(run_dir / "validation_report.json", report)
    return report


def launch(args):
    spec = read_json(args.spec)
    spec_check(spec)
    pf = read_json(args.preflight)
    sm = read_json(args.smoke)
    if pf["status"] != "PASS" or pf["spec_sha256"] != sha(args.spec) or sm["status"] != "SUCCEEDED" or sm["spec_sha256"] != sha(args.spec):
        raise ValueError("matching preflight and smoke success required")
    run_dir = Path(args.dir)
    if run_dir.exists() or not args.run_id or not all(c.isalnum() or c in "_-" for c in args.run_id):
        raise ValueError("new safe run directory and run ID required")
    if run_dir.name != args.run_id:
        raise ValueError("run directory basename must equal run ID")
    run_dir.mkdir(parents=True)
    shutil.copyfile(args.spec, run_dir / "spec.json")
    shutil.copyfile(args.smoke, run_dir / "smoke_test.json")
    write_json(run_dir / "run_manifest.json", {"run_id": args.run_id, "created_at": now(), "spec_sha256": sha(args.spec), "git_sha": pf["git_sha"], "git_dirty": pf["git_dirty"], "command": spec["command"], "inputs": pf["inputs"], "expected_outputs": spec.get("expected_outputs", [])})
    session = "researchops_" + args.run_id
    subprocess.run(["tmux", "new-session", "-d", "-s", session, sys.executable, str(Path(__file__).resolve()), "_worker", "--dir", str(run_dir.resolve())], check=True)
    deadline = time.monotonic() + args.health_seconds
    marker = spec.get("startup_marker")
    while time.monotonic() < deadline:
        terminal = run_dir / "terminal_status.json"
        status = run_dir / "worker" / "worker_status.json"
        if marker and (run_dir / marker).is_file():
            break
        if terminal.exists():
            break
        if not marker and status.exists() and read_json(status).get("pid"):
            break
        time.sleep(.1)
    healthy = (run_dir / marker).is_file() if marker else status.exists() and bool(read_json(status).get("pid"))
    print(json.dumps({"run_id": args.run_id, "session": session, "startup_health_passed": healthy if marker else None, "startup_process_seen": status.exists(), "terminal": str(terminal), "status_command": f"python3 {Path(__file__).resolve()} status --dir {run_dir.resolve()}"}, ensure_ascii=False))
    return 0 if healthy else 1


def status(args):
    run_dir = Path(args.dir)
    terminal = run_dir / "terminal_status.json"
    if terminal.exists():
        value = read_json(terminal)
    else:
        value = {"state": "UNKNOWN", "reason": "terminal status absent; inspect worker log and process"}
        worker_status = run_dir / "worker" / "worker_status.json"
        if worker_status.exists():
            ws = read_json(worker_status)
            pid = ws.get("pid")
            if pid and Path(f"/proc/{pid}").exists():
                value = {"state": "RUNNING", "pid": pid}
    print(json.dumps(value, ensure_ascii=False))
    return 0


def notify(args):
    run_dir = Path(args.dir)
    event = read_json(run_dir / "notification_event.json")
    ledger_path = run_dir / "notification_receipts.json"
    ledger = read_json(ledger_path) if ledger_path.exists() else {"event_id": event["event_id"], "attempts": []}
    if args.windows_queue:
        queue = Path(args.windows_queue)
        queue.mkdir(parents=True, exist_ok=True)
        target = queue / (event["event_id"] + ".json")
        if not target.exists():
            write_json(target, event)
        ack = queue / (event["event_id"] + ".ack.json")
        ledger["attempts"].append({"channel": "windows", "time": now(), "status": "ACKED" if ack.exists() else "QUEUED", "event_id": event["event_id"]})
    if args.codex_thread:
        already_queued = any(x.get("channel") == "codex" and x.get("status") == "QUEUED" for x in ledger["attempts"])
        if already_queued:
            ledger["attempts"].append({"channel": "codex", "time": now(), "status": "ALREADY_QUEUED"})
        else:
            proc = subprocess.run(["codex", "queue", "--thread", args.codex_thread, "--message", f"ResearchOps event {event['event_id']}: run {event['run_id']} reached {event['state']}. Inspect {event['run_dir']}/terminal_status.json"], capture_output=True, text=True)
            ledger["attempts"].append({"channel": "codex", "time": now(), "status": "QUEUED" if proc.returncode == 0 else "FAILED", "exit_code": proc.returncode})
    write_json(ledger_path, ledger)
    print(json.dumps(ledger["attempts"][-2:], ensure_ascii=False))
    return 0


def cleanup(args):
    run_dir = Path(args.dir).resolve()
    manifest = read_json(args.manifest)
    report = {"time": now(), "deleted": [], "skipped": []}
    terminal = run_dir / "terminal_status.json"
    safe_terminal = terminal.is_file() and read_json(terminal).get("state") in ("SUCCEEDED", "FAILED", "INCOMPLETE", "INTERRUPTED", "TIMED_OUT")
    for relative in manifest["relative_files"]:
        p = run_dir / relative
        parts = Path(relative).parts
        within = p.resolve() == run_dir or run_dir in p.resolve().parents
        symlink_component = any((run_dir.joinpath(*parts[:i])).is_symlink() for i in range(1, len(parts) + 1))
        if not safe_terminal or Path(relative).is_absolute() or ".." in parts or not parts or parts[0] not in ("tmp", "cache") or symlink_component or not p.is_file() or not within:
            report["skipped"].append({"path": relative, "reason": "unsafe or absent"})
            continue
        if not args.apply:
            report["skipped"].append({"path": relative, "reason": "dry run"})
            continue
        size = p.stat().st_size
        p.unlink()
        report["deleted"].append({"path": relative, "bytes": size, "reason": "approved reproducible temporary file"})
    write_json(run_dir / "cleanup_report.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 0


def publish(args):
    run_dir = Path(args.dir)
    names = ["run_manifest.json", "smoke_test.json", "terminal_status.json", "validation_report.json", "notification_receipts.json", "cleanup_report.json"]
    rows = []
    for name in names:
        p = run_dir / name
        rows.append({"artifact": name, "present": p.is_file(), "sha256": sha(p) if p.is_file() else "", "publishable": p.is_file() and name != "notification_receipts.json"})
    with open(run_dir / "artifact_inventory.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preflight", "smoke", "launch", "status", "validate", "notify", "publish", "cleanup", "_worker"):
        p = commands.add_parser(command)
        if command in ("preflight", "smoke", "launch"):
            p.add_argument("--spec", required=True)
        if command in ("smoke", "launch"):
            p.add_argument("--preflight", required=True)
        if command == "preflight":
            p.add_argument("--output", required=True)
        if command == "launch":
            p.add_argument("--smoke", required=True)
            p.add_argument("--run-id", required=True)
            p.add_argument("--health-seconds", type=float, default=10)
        if command in ("smoke", "launch", "status", "validate", "notify", "publish", "cleanup", "_worker"):
            p.add_argument("--dir", required=True)
        if command == "notify":
            p.add_argument("--windows-queue")
            p.add_argument("--codex-thread")
        if command == "cleanup":
            p.add_argument("--manifest", required=True)
            p.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.command == "preflight": return preflight(args)
    if args.command == "smoke": return smoke(args)
    if args.command == "launch": return launch(args)
    if args.command == "status": return status(args)
    if args.command == "validate":
        run_dir = Path(args.dir)
        report = validate_dir(run_dir, read_json(run_dir / "spec.json"))
        print(json.dumps(report, ensure_ascii=False))
        return 0 if report["valid"] else 1
    if args.command == "notify": return notify(args)
    if args.command == "publish": return publish(args)
    if args.command == "cleanup": return cleanup(args)
    if args.command == "_worker": return worker(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"ResearchOps error: {exc}", file=sys.stderr)
        sys.exit(2)
