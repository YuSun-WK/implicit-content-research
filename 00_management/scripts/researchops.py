#!/usr/bin/env python3
"""ResearchOps V1.1: conservative single-worker runner; no implicit research execution."""
import argparse
from contextlib import nullcontext
import csv
import fcntl
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
        temp = f.name
    os.replace(temp, path)


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def relative_path(value):
    p = Path(value)
    return bool(p.parts) and not p.is_absolute() and ".." not in p.parts and not any(x in ("", ".") for x in p.parts)


def contract_check(contract, kind, mode):
    if not isinstance(contract, dict) or not relative_path(contract.get("summary_path", "")):
        raise ValueError("contract.summary_path must be a relative file")
    if not isinstance(contract.get("outputs"), list) or not contract["outputs"]:
        raise ValueError("contract.outputs must be nonempty")
    for item in contract["outputs"]:
        if not isinstance(item, dict) or not relative_path(item.get("path", "")) or item.get("format") not in ("json", "jsonl", "csv", "text"):
            raise ValueError("invalid output contract")
        if not isinstance(item.get("min_records", 1), int) or item.get("min_records", 1) < 1:
            raise ValueError("invalid min_records")
    threshold = "min_samples" if kind == "inference" else "min_optimizer_steps"
    if not isinstance(contract.get(threshold), int) or contract[threshold] < (5 if mode == "research" and kind == "inference" else 2 if mode == "research" else 1):
        raise ValueError(f"contract.{threshold} below required minimum")
    if not isinstance(contract.get("required_metrics", []), list):
        raise ValueError("required_metrics must be a list")


def spec_check(spec):
    if spec.get("mode") not in ("synthetic", "research") or spec.get("task_kind") not in ("inference", "training"):
        raise ValueError("mode and task_kind required")
    if spec.get("workers", 1) != 1:
        raise ValueError("multi-worker launch is not supported")
    for key in ("command", "smoke_command"):
        if not isinstance(spec.get(key), list) or not spec[key] or not all(isinstance(x, str) and x for x in spec[key]):
            raise ValueError(f"explicit {key} argv required")
    if spec["command"] == spec["smoke_command"]:
        raise ValueError("smoke_command must differ from formal command")
    notifications = spec.get("notifications", {})
    if spec["mode"] == "research" and notifications.get("windows_queue") and notifications.get("windows_ack") not in ("DISPLAY_REQUESTED", "USER_CONFIRMED"):
        raise ValueError("notifications.windows_ack must explicitly state the valid Windows receipt")
    if not isinstance(spec.get("cwd"), str) or not Path(spec["cwd"]).is_dir():
        raise ValueError("cwd must exist")
    if not isinstance(spec.get("timeout_seconds"), (int, float)) or spec["timeout_seconds"] <= 0:
        raise ValueError("positive timeout_seconds required")
    if not isinstance(spec.get("smoke_timeout_seconds"), (int, float)) or spec["smoke_timeout_seconds"] <= 0:
        raise ValueError("positive smoke_timeout_seconds required")
    if not relative_path(spec.get("startup_marker", "")):
        raise ValueError("startup_marker required")
    contract_check(spec.get("smoke_expect"), spec["task_kind"], spec["mode"])
    contract_check(spec.get("result_expect"), spec["task_kind"], spec["mode"])
    if spec["smoke_expect"]["summary_path"] == spec["result_expect"]["summary_path"] and spec.get("smoke_output_dir") == spec.get("run_output_dir") and spec.get("smoke_output_dir") is not None:
        raise ValueError("smoke and formal output directories must differ")
    if spec["mode"] == "research":
        if not re.fullmatch(r"[a-z][a-z0-9_]*", spec.get("project_name", "")) or not spec.get("approval_record"):
            raise ValueError("research project name and approval record required")
        if not spec.get("expected_git_sha") or not spec.get("config") or not spec.get("model") or not spec.get("inputs"):
            raise ValueError("research launch requires fixed git/config/model/inputs")
        if "gpu_index" not in spec or not isinstance(spec.get("min_gpu_free_mib"), int):
            raise ValueError("research launch requires GPU allocation")
        if not spec.get("model", {}).get("version") or not spec.get("model", {}).get("manifest_sha256"):
            raise ValueError("fixed model version and manifest hash required")
        for item in spec["inputs"]:
            if not item.get("version") or not item.get("sha256"):
                raise ValueError("fixed input version and hash required")


def git_snapshot(cwd):
    a = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True)
    b = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True)
    return {"sha": a.stdout.strip() if a.returncode == 0 else None, "dirty": bool(b.stdout.strip()) if b.returncode == 0 else None}


def gpu_snapshot(index, lock_dir):
    query = subprocess.run(["nvidia-smi", "--query-gpu=index,uuid,memory.total,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    selected = None
    if query.returncode == 0:
        for line in query.stdout.splitlines():
            try:
                number, uuid, total_text, used_text = (x.strip() for x in line.split(","))
                i, total, used = int(number), int(total_text), int(used_text)
                if i == index:
                    selected = {"index": i, "uuid": uuid, "total_mib": total, "used_mib": used, "free_mib": total-used}
            except ValueError:
                pass
    processes = subprocess.run(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid,used_gpu_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    if selected is not None:
        selected["compute_process_count"] = len([x for x in processes.stdout.splitlines() if x.strip() and x.split(",")[0].strip() == selected["uuid"]]) if processes.returncode == 0 else None
        selected["reserved"] = (Path(lock_dir) / f"gpu_{index}.json").exists()
    return selected


def preflight_data(spec, spec_path, lock_dir=None):
    spec_check(spec)
    cwd = Path(spec["cwd"]).resolve()
    g = git_snapshot(cwd)
    disk = shutil.disk_usage(cwd)
    evidence = {"time": now(), "spec_sha256": digest(spec_path), "git": g, "cwd": str(cwd), "python_executable": str(Path(sys.executable).resolve()),
                "python_version": sys.version.split()[0], "disk_free_bytes": disk.free, "tmux_available": shutil.which("tmux") is not None,
                "config": None, "inputs": [], "model": None, "dependencies": {}, "gpu": None, "status": "PASS", "failures": []}
    def fail(reason):
        evidence["failures"].append(reason)
        evidence["status"] = "FAIL"
    if not evidence["tmux_available"] or disk.free < spec.get("min_disk_free_bytes", 0):
        fail("tmux/disk gate")
    if spec.get("expected_git_sha") and g["sha"] != spec["expected_git_sha"]:
        fail("Git SHA changed")
    if spec["mode"] == "research" and g["dirty"] is not False:
        fail("research worktree dirty or unavailable")
    config = spec.get("config")
    if config:
        p = Path(config["path"])
        ok = p.is_file() and digest(p) == config.get("sha256")
        evidence["config"] = {"path": str(p), "sha256": digest(p) if p.is_file() else None, "ok": ok}
        if not ok: fail("config hash mismatch")
    for item in spec.get("inputs", []):
        p = Path(item["path"])
        ok = p.is_file() and digest(p) == item.get("sha256")
        evidence["inputs"].append({"path": str(p), "version": item.get("version"), "sha256": digest(p) if p.is_file() else None, "ok": ok})
        if not ok: fail("input hash mismatch")
    model = spec.get("model")
    if model:
        p = Path(model["manifest_path"])
        ok = p.is_file() and digest(p) == model.get("manifest_sha256")
        evidence["model"] = {"version": model.get("version"), "manifest_sha256": digest(p) if p.is_file() else None, "ok": ok}
        if not ok: fail("model manifest mismatch")
    for module in spec.get("dependencies", []):
        try:
            version = importlib.metadata.version(module)
        except importlib.metadata.PackageNotFoundError:
            version = None
        try:
            available = importlib.util.find_spec(module) is not None
        except ModuleNotFoundError:
            available = False
        evidence["dependencies"][module] = {"available": available, "version": version}
        if not available: fail("missing dependency: " + module)
    if "gpu_index" in spec:
        lock_dir = lock_dir or spec.get("gpu_lock_dir", "/home/ubuntu/data/my_project/researchops/locks")
        try: evidence["gpu"] = gpu_snapshot(spec["gpu_index"], lock_dir)
        except OSError: evidence["gpu"] = None
        if evidence["gpu"] is None or evidence["gpu"]["free_mib"] < spec.get("min_gpu_free_mib", 0) or evidence["gpu"]["reserved"] or (spec["mode"] == "research" and (evidence["gpu"]["compute_process_count"] is None or evidence["gpu"]["compute_process_count"] > spec.get("allowed_existing_gpu_processes", 0))):
            fail("GPU memory/reservation gate")
    return evidence


def preflight(args):
    spec = read(args.spec)
    evidence = preflight_data(spec, args.spec)
    atomic(args.output, evidence)
    return 0 if evidence["status"] == "PASS" else 1


def pid_identity(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
        return fields[19]  # field 22: process start ticks
    except (OSError, IndexError):
        return None


def alive(record):
    pid = record.get("pid")
    return bool(pid and record.get("pid_start_ticks") and pid_identity(pid) == record["pid_start_ticks"])


def live_group_members(pgid):
    members = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit(): continue
        try:
            if path.stat().st_uid != os.getuid(): continue
            fields = (path / "stat").read_text().rsplit(") ", 1)[1].split()
            if int(fields[2]) == pgid and fields[0] != "Z": members.append(int(path.name))
        except (OSError, ValueError, IndexError): continue
    return members


def file_records(path, fmt):
    if fmt == "json":
        value = read(path)
        return len(value) if isinstance(value, list) else 1
    if fmt == "jsonl":
        lines = [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
        for line in lines: json.loads(line)
        return len(lines)
    if fmt == "csv":
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            if not rows or not all(rows[0].keys()): raise ValueError("invalid CSV")
            return len(rows)
    return len([x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()])


def validate_artifacts(base, contract, process_record):
    findings, errors = [], []
    for item in contract["outputs"]:
        p = base / item["path"]
        try:
            if p.is_symlink() or not p.is_file(): raise ValueError("missing or symlink")
            count = file_records(p, item["format"])
            if count < item.get("min_records", 1): raise ValueError("insufficient records")
            findings.append({"path": item["path"], "records": count, "sha256": digest(p), "valid": True})
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            findings.append({"path": item["path"], "valid": False, "reason": str(exc)})
            errors.append(item["path"] + ": " + str(exc))
    summary = base / contract["summary_path"]
    try:
        if summary.is_symlink() or not summary.is_file(): raise ValueError("summary missing or symlink")
        data = read(summary)
        if not isinstance(data, dict) or data.get("format_ok") is not True: raise ValueError("format_ok missing or false")
        key = "sample_count" if contract.get("min_samples") else "optimizer_steps"
        minimum = contract.get("min_samples", contract.get("min_optimizer_steps"))
        if not isinstance(data.get(key), int) or data[key] < minimum: raise ValueError(f"{key} below minimum")
        if contract.get("require_model_loaded") and data.get("model_loaded") is not True: raise ValueError("model not loaded")
        metrics = data.get("metrics", {})
        for name in contract.get("required_metrics", []):
            if not isinstance(metrics.get(name), (int, float)): raise ValueError("missing/non-numeric metric: " + name)
            raw = data.get("raw_metrics", {})
            if name not in raw or not isinstance(raw[name], list) or not raw[name]: raise ValueError("raw metric missing: " + name)
            average = sum(raw[name]) / len(raw[name])
            if abs(average - metrics[name]) > contract.get("metric_tolerance", 1e-6): raise ValueError("metric not reproducible: " + name)
        summary_result = {"valid": True, "sha256": digest(summary), key: data[key], "metrics": metrics}
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        summary_result = {"valid": False, "reason": str(exc)}
        errors.append("summary: " + str(exc))
    process_success = process_record.get("state") == "SUCCEEDED" and process_record.get("exit_code") == 0
    return {"checked_at": now(), "process_success": process_success, "artifacts_complete": not errors,
            "scientific_validation_passed": process_success and not errors, "outputs": findings, "summary": summary_result, "errors": errors,
            "github_upload_verified": False, "overall_task_complete": False}


def execute(command, cwd, timeout, base, label, env_extra=None):
    base.mkdir(parents=True, exist_ok=False)
    record = {"state": "STARTING", "started_at": now(), "command": command, "cwd": cwd, "timeout_seconds": timeout}
    status_path = base / f"{label}_status.json"
    atomic(status_path, record)
    start = time.monotonic()
    try:
        env = os.environ.copy()
        env.update(env_extra or {})
        env["RESEARCHOPS_OUTPUT_DIR"] = str(base.resolve())
        with (base / f"{label}.log").open("wb") as log:
            proc = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=env)
            record.update(state="RUNNING", pid=proc.pid, pid_start_ticks=pid_identity(proc.pid))
            atomic(status_path, record)
            try:
                code = proc.wait(timeout=timeout)
                state = "SUCCEEDED" if code == 0 else "FAILED"
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                code, state = proc.returncode, "TIMED_OUT"
            except KeyboardInterrupt:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait()
                code, state = proc.returncode, "INTERRUPTED"
            residual = live_group_members(proc.pid)
            if residual:
                record["residual_group_detected"] = True
                try: os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                time.sleep(.2)
                if live_group_members(proc.pid):
                    try: os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                record["residual_group_after_kill"] = bool(live_group_members(proc.pid))
                if state == "SUCCEEDED": state = "INCOMPLETE"
    except OSError as exc:
        code, state = None, "FAILED"
        record["reason"] = f"process spawn failed: {exc}"
    record.update(state=state, exit_code=code, finished_at=now(), elapsed_seconds=round(time.monotonic()-start, 3))
    atomic(status_path, record)
    return record


def smoke(args):
    spec = read(args.spec)
    spec_check(spec)
    pf = read(args.preflight)
    if pf.get("status") != "PASS" or pf.get("spec_sha256") != digest(args.spec):
        raise ValueError("matching preflight required")
    base = Path(args.dir)
    if base.exists(): raise ValueError("smoke directory must be new")
    result = execute(spec["smoke_command"], spec["cwd"], spec["smoke_timeout_seconds"], base, "smoke", {"RESEARCHOPS_PHASE": "smoke"})
    validation = validate_artifacts(base, spec["smoke_expect"], result)
    evidence = {"status": "SUCCEEDED" if validation["scientific_validation_passed"] else "FAILED", "spec_sha256": digest(args.spec),
                "process": result, "validation": validation, "smoke_dir": str(base.resolve())}
    atomic(base / "smoke_test.json", evidence)
    return 0 if evidence["status"] == "SUCCEEDED" else 1


def reserve_gpu(spec, run_dir):
    if "gpu_index" not in spec: return None
    lock_dir = Path(spec.get("gpu_lock_dir", "/home/ubuntu/data/my_project/researchops/locks"))
    lock_dir.mkdir(parents=True, exist_ok=True)
    path = lock_dir / f"gpu_{spec['gpu_index']}.json"
    with path.open("x", encoding="utf-8") as f:
        json.dump({"run_dir": str(run_dir.resolve()), "created_at": now(), "state": "PENDING"}, f)
    return path


def release_gpu(path, run_dir):
    if path and Path(path).is_file():
        value = read(path)
        if value.get("run_dir") == str(Path(run_dir).resolve()): Path(path).unlink()


def worker(args):
    run_dir = Path(args.dir)
    spec = read(run_dir / "spec.json")
    lock = run_dir / "gpu_reservation_path.json"
    lock_path = read(lock)["path"] if lock.exists() else None
    try:
        env = {"RESEARCHOPS_RUN_ID": run_dir.name, "RESEARCHOPS_PHASE": "formal"}
        if "gpu_index" in spec: env["CUDA_VISIBLE_DEVICES"] = str(spec["gpu_index"])
        result = execute(spec["command"], spec["cwd"], spec["timeout_seconds"], run_dir / "worker", "worker", env)
        validation = validate_artifacts(run_dir / "worker", spec["result_expect"], result)
        atomic(run_dir / "validation_report.json", validation)
        state = result["state"] if result["state"] != "SUCCEEDED" else ("SUCCEEDED" if validation["scientific_validation_passed"] else "INCOMPLETE")
        terminal = {"state": state, "process_success": validation["process_success"], "artifacts_complete": validation["artifacts_complete"],
                    "scientific_validation_passed": validation["scientific_validation_passed"], "github_upload_verified": False, "overall_task_complete": False,
                    "exit_code": result["exit_code"], "elapsed_seconds": result["elapsed_seconds"], "finished_at": now(), "reason": result.get("reason") or "; ".join(validation["errors"])}
        atomic(run_dir / "terminal_status.json", terminal)
        event = {"event_id": hashlib.sha256((str(run_dir.resolve())+state).encode()).hexdigest()[:24], "run_id": run_dir.name,
                 "state": state, "created_at": now(), "run_dir": str(run_dir.resolve())}
        atomic(run_dir / "notification_event.json", event)
        destinations = spec.get("notifications", {})
        if destinations: notify(argparse.Namespace(dir=str(run_dir), windows_queue=destinations.get("windows_queue"), codex_thread=destinations.get("codex_thread"), resume=False, maintenance_config=destinations.get("maintenance_config")))
        return 0 if state == "SUCCEEDED" else 1
    finally:
        release_gpu(lock_path, run_dir)


def marker_valid(path, run_id, kind):
    try:
        data = read(path)
        key = "completed_samples" if kind == "inference" else "completed_optimizer_steps"
        return data.get("run_id") == run_id and isinstance(data.get(key), int) and data[key] >= 1
    except (OSError, ValueError, json.JSONDecodeError):
        return False


def launch(args):
    spec = read(args.spec)
    spec_check(spec)
    pf, sm = read(args.preflight), read(args.smoke)
    if pf.get("status") != "PASS" or pf.get("spec_sha256") != digest(args.spec) or sm.get("status") != "SUCCEEDED" or sm.get("spec_sha256") != digest(args.spec):
        raise ValueError("matching successful preflight and smoke required")
    if Path(sm.get("smoke_dir", "")).resolve() == Path(args.dir).resolve(): raise ValueError("smoke/formal directory collision")
    fresh = preflight_data(spec, args.spec)
    if fresh["status"] != "PASS": raise ValueError("fresh launch preflight failed: " + "; ".join(fresh["failures"]))
    keys = ("git", "config", "inputs", "model", "python_executable", "python_version", "dependencies")
    if any(fresh[k] != pf.get(k) for k in keys): raise ValueError("fixed code/config/input/model/environment changed since preflight")
    run_dir = Path(args.dir)
    if run_dir.exists() or not re.fullmatch(r"[a-zA-Z0-9_-]+", args.run_id or "") or run_dir.name != args.run_id:
        raise ValueError("new safe run ID/directory required")
    lock_path = reserve_gpu(spec, run_dir)
    try:
        run_dir.mkdir(parents=True)
        shutil.copyfile(args.spec, run_dir / "spec.json")
        shutil.copyfile(args.smoke, run_dir / "smoke_test.json")
        shutil.copyfile(Path(sm["smoke_dir"]) / "smoke.log", run_dir / "smoke.log")
        atomic(run_dir / "launch_preflight.json", fresh)
        if spec.get("notifications", {}).get("windows_ack"):
            atomic(run_dir / "notification_policy.json", {"windows_ack": spec["notifications"]["windows_ack"]})
        if lock_path: atomic(run_dir / "gpu_reservation_path.json", {"path": str(lock_path)})
        atomic(run_dir / "run_manifest.json", {"run_id": args.run_id, "created_at": now(), "spec_sha256": digest(args.spec),
               "git": fresh["git"], "config": fresh["config"], "inputs": fresh["inputs"], "model": fresh["model"],
               "python_executable": fresh["python_executable"], "dependencies": fresh["dependencies"], "gpu": fresh["gpu"],
               "command": spec["command"], "seed": spec.get("seed"), "expected": spec["result_expect"]})
        session = "researchops_" + args.run_id
        proc = subprocess.run(["tmux", "new-session", "-d", "-s", session, sys.executable, str(Path(__file__).resolve()), "_worker", "--dir", str(run_dir.resolve())], capture_output=True, text=True)
        if proc.returncode: raise ValueError("tmux launch failed: " + proc.stderr)
        deadline = time.monotonic() + args.health_seconds
        marker = run_dir / "worker" / spec["startup_marker"]
        worker_status = run_dir / "worker" / "worker_status.json"
        passed = False
        reason = "startup marker timeout"
        while time.monotonic() < deadline:
            terminal = run_dir / "terminal_status.json"
            if terminal.exists():
                reason = "run reached terminal state during startup: " + read(terminal).get("state", "UNKNOWN")
                break
            if marker.exists():
                if not marker_valid(marker, args.run_id, spec["task_kind"]):
                    reason = "invalid startup marker"
                    break
                time.sleep(args.health_grace_seconds)
                ws = read(worker_status) if worker_status.exists() else {}
                if terminal.exists() or not alive(ws):
                    reason = "worker exited immediately after marker"
                    break
                passed = True
                reason = "valid first computation marker and live worker"
                break
            time.sleep(.1)
        result = {"run_id": args.run_id, "session": session, "startup_health_passed": passed, "reason": reason,
                  "terminal": str(run_dir / "terminal_status.json"), "status_command": f"python3 {Path(__file__).resolve()} status --dir {run_dir.resolve()}"}
        atomic(run_dir / "startup_health.json", result)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if passed else 1
    except Exception:
        if not run_dir.exists(): release_gpu(lock_path, run_dir)
        raise


def status(args):
    run_dir = Path(args.dir)
    terminal = run_dir / "terminal_status.json"
    if terminal.exists(): value = read(terminal)
    else:
        ws_path = run_dir / "worker" / "worker_status.json"
        ws = read(ws_path) if ws_path.exists() else {}
        value = {"state": "RUNNING" if alive(ws) else "UNKNOWN", "reason": "terminal absent; PID identity checked; inspect logs before recovery",
                 "pid": ws.get("pid"), "pid_start_ticks": ws.get("pid_start_ticks")}
    print(json.dumps(value, ensure_ascii=False))
    return 0


def validate(args):
    run_dir = Path(args.dir)
    terminal = run_dir / "terminal_status.json"
    worker_status = run_dir / "worker" / "worker_status.json"
    if not terminal.is_file() or not worker_status.is_file(): raise ValueError("terminal/worker evidence missing")
    term, process = read(terminal), read(worker_status)
    report = validate_artifacts(run_dir / "worker", read(run_dir / "spec.json")["result_expect"], process)
    startup_path = run_dir / "startup_health.json"
    report["startup_health_passed"] = startup_path.is_file() and read(startup_path).get("startup_health_passed") is True
    if not report["startup_health_passed"]:
        report["errors"].append("startup health did not pass")
    if term.get("exit_code") != process.get("exit_code") or term.get("state") != "SUCCEEDED":
        report["scientific_validation_passed"] = False
        report["errors"].append("terminal/worker exit mismatch or non-success terminal")
    receipt = run_dir / "publish_receipt.json"
    report["github_upload_verified"] = receipt.is_file() and read(receipt).get("verified") is True
    report["overall_task_complete"] = report["scientific_validation_passed"] and report["startup_health_passed"] and report["github_upload_verified"]
    atomic(run_dir / "validation_report.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["scientific_validation_passed"] and report["startup_health_passed"] else 1


def queue_windows_event(queue, event):
    if not queue.is_dir() or queue.is_symlink(): raise ValueError("Windows queue must be a verified existing directory")
    lock_path = queue / ".notification_maintenance.lock"
    if lock_path.is_symlink(): raise ValueError("notification lock symlink")
    with open(lock_path, "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        history = queue / "notification_history.sqlite3"
        if history.is_symlink(): raise ValueError("notification history symlink")
        if history.exists():
            with sqlite3.connect(f"file:{history}?mode=ro", uri=True) as db:
                if db.execute("SELECT 1 FROM cleaned_events WHERE event_id=?", (event["event_id"],)).fetchone():
                    raise ValueError("event already cleaned; refusing duplicate delivery")
        target = queue / (event["event_id"] + ".json")
        if target.is_symlink(): raise ValueError("notification event symlink")
        if not target.exists(): atomic(target, event)
        elif read(target) != event: raise ValueError("event id collision")
        ack = queue / (event["event_id"] + ".ack.json")
        if ack.is_symlink(): raise ValueError("notification ACK symlink")
        if ack.is_file():
            try:
                content = read(ack)
                if content.get("event_id") == event["event_id"] and content.get("channel") == "windows" and content.get("status") in ("DISPLAY_REQUESTED", "USER_CONFIRMED"):
                    return content["status"]
            except (ValueError, json.JSONDecodeError): pass
        return "QUEUED"


def notify(args):
    run_dir = Path(args.dir)
    event = read(run_dir / "notification_event.json")
    ledger_path = run_dir / "notification_receipts.json"
    ledger = read(ledger_path) if ledger_path.exists() else {"event_id": event["event_id"], "attempts": []}
    if ledger["event_id"] != event["event_id"]: raise ValueError("notification event mismatch")
    if args.windows_queue:
        win_status = queue_windows_event(Path(args.windows_queue), event)
        if not any(x.get("channel") == "windows" and x.get("status") == win_status for x in ledger["attempts"]):
            ledger["attempts"].append({"channel": "windows", "time": now(), "status": win_status, "event_id": event["event_id"]})
    if args.codex_thread:
        ack = run_dir / "codex_consumed_ack.json"
        consumed = ack.is_file() and read(ack).get("event_id") == event["event_id"]
        prior = any(x.get("channel") == "codex" and x.get("status") in ("QUEUED", "CONSUMED") for x in ledger["attempts"])
        if consumed:
            if not any(x.get("channel") == "codex" and x.get("status") == "CONSUMED" for x in ledger["attempts"]):
                ledger["attempts"].append({"channel": "codex", "time": now(), "status": "CONSUMED"})
        elif prior:
            pass
        else:
            command = ["codex", "queue", "--thread", args.codex_thread,
                       "--message", f"ResearchOps event {event['event_id']}: run {event['run_id']} reached {event['state']}. Audit terminal_status.json and validation_report.json in {event['run_dir']}; then record consume ACK for this event."]
            if getattr(args, "resume", False): command.append("--resume")
            try:
                proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
                status_value = "QUEUED" if proc.returncode == 0 and "failed resume" not in proc.stderr.lower() else "FAILED"
                ledger["attempts"].append({"channel": "codex", "time": now(), "status": status_value, "exit_code": proc.returncode,
                                           "resume_requested": getattr(args, "resume", False), "resume_warning": "failed resume" in proc.stderr.lower()})
            except (OSError, subprocess.TimeoutExpired):
                ledger["attempts"].append({"channel": "codex", "time": now(), "status": "FAILED", "reason": "queue command unavailable or timed out"})
    ledger["attempts"] = ledger["attempts"][-100:]
    atomic(ledger_path, ledger)
    if args.windows_queue and getattr(args, "maintenance_config", None):
        try:
            config_path = Path(args.maintenance_config)
            if not config_path.is_file() or config_path.is_symlink(): raise ValueError("maintenance config unavailable")
            config = read(config_path)
            if Path(config["queue"]).resolve() != Path(args.windows_queue).resolve(): raise ValueError("maintenance queue mismatch")
            notification_maintain(argparse.Namespace(queue=args.windows_queue, run_root=config["run_root"],
                dependency_index=config["dependency_index"], retention_days=config.get("retention_days", 7), apply=True))
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
            ledger["attempts"].append({"channel": "maintenance", "time": now(), "status": "FAILED", "reason": str(exc)[:200]})
            ledger["attempts"] = ledger["attempts"][-100:]
            atomic(ledger_path, ledger)
    print(json.dumps(ledger["attempts"][-2:], ensure_ascii=False))
    return 0


def ack(args):
    event = read(Path(args.dir) / "notification_event.json")
    if args.event_id != event["event_id"]: raise ValueError("event_id mismatch")
    if args.channel != "codex": raise ValueError("only Codex consumes via this command; Windows writes its own display ACK")
    atomic(Path(args.dir) / "codex_consumed_ack.json", {"event_id": args.event_id, "channel": "codex", "status": "CONSUMED", "time": now()})
    return 0


def file_in_use(path):
    target = path.stat()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit(): continue
        try:
            if proc.stat().st_uid != os.getuid(): continue
            for fd in (proc / "fd").iterdir():
                try:
                    s = fd.stat()
                    if s.st_dev == target.st_dev and s.st_ino == target.st_ino: return True
                except OSError: continue
        except OSError: continue
    return False


def notification_maintain(args):
    """Conservative queue-only cleanup. Run evidence is never removed here."""
    def safe_record(path):
        return read(path) if path.is_file() and not path.is_symlink() else {}
    queue = Path(args.queue)
    root = Path(args.run_root).resolve()
    if not queue.is_dir() or queue.is_symlink() or not root.is_dir() or root.is_symlink():
        raise ValueError("verified queue and run root required")
    if args.retention_days < 0: raise ValueError("negative retention")
    db_path = queue / "notification_history.sqlite3"
    if db_path.is_symlink(): raise ValueError("history symlink")
    report = {"time": now(), "dry_run": not args.apply, "retention_days": args.retention_days,
              "deleted": [], "retained": [], "released_bytes": 0}
    lock_path = queue / ".notification_maintenance.lock"
    if lock_path.is_symlink(): raise ValueError("lock symlink")
    lock_context = open(lock_path, "a+") if args.apply or lock_path.exists() else nullcontext(None)
    with lock_context as lock:
        if lock: fcntl.flock(lock, fcntl.LOCK_EX)
        db = sqlite3.connect(db_path) if args.apply else (sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) if db_path.exists() else None)
        try:
            if args.apply:
                db.execute("CREATE TABLE IF NOT EXISTS cleaned_events (event_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, final_state TEXT NOT NULL, windows_status TEXT NOT NULL, codex_status TEXT NOT NULL, github_status TEXT NOT NULL, completed_at TEXT NOT NULL, cleaned_at TEXT NOT NULL, reason TEXT NOT NULL)")
                db.commit()
            tombstones = {}
            if db:
                try: tombstones = {r[0]: (r[1], r[2]) for r in db.execute("SELECT event_id,run_id,final_state FROM cleaned_events")}
                except sqlite3.OperationalError: pass
            for event_file in sorted(queue.glob("*.json")):
                event_id = event_file.stem
                if not re.fullmatch(r"[a-f0-9]{24}", event_id): continue
                ack_file = queue / (event_id + ".ack.json")
                reasons = []
                win = {}
                if event_file.is_symlink() or ack_file.is_symlink(): reasons.append("symlink")
                if reasons:
                    report["retained"].append({"event_id": event_id, "state": "FAILED", "reasons": reasons})
                    continue
                try:
                    event = read(event_file)
                    if event.get("event_id") != event_id: reasons.append("event id mismatch")
                    run_dir = Path(event.get("run_dir", "/"))
                    if (not run_dir.is_absolute() or ".." in run_dir.parts or run_dir.is_symlink()
                        or not (run_dir.resolve() == root or root in run_dir.resolve().parents)
                        or any(parent.is_symlink() for parent in (run_dir, *run_dir.parents) if parent != root and root in parent.parents)):
                        raise ValueError("run outside root or symlink")
                    run_event = run_dir / "notification_event.json"
                    if not run_event.is_file() or run_event.is_symlink() or read(run_event) != event: reasons.append("run event mismatch")
                    terminal = safe_record(run_dir / "terminal_status.json")
                    if terminal.get("state") not in ("SUCCEEDED", "FAILED", "INCOMPLETE", "INTERRUPTED", "TIMED_OUT"): reasons.append("no legal terminal")
                    worker_status_path = run_dir / "worker" / "worker_status.json"
                    if worker_status_path.is_symlink(): reasons.append("worker status symlink")
                    elif worker_status_path.is_file() and alive(read(worker_status_path)): reasons.append("worker still running")
                    policy_path = run_dir / "notification_policy.json"
                    policy = safe_record(policy_path)
                    required = policy.get("windows_ack")
                    if required not in ("DISPLAY_REQUESTED", "USER_CONFIRMED"): reasons.append("missing valid notification policy")
                    win = safe_record(ack_file)
                    if win.get("event_id") != event_id or win.get("channel") != "windows" or win.get("status") != required: reasons.append("Windows ACK incomplete")
                    codex_path = run_dir / "codex_consumed_ack.json"
                    codex = safe_record(codex_path)
                    if codex.get("event_id") != event_id or codex.get("status") != "CONSUMED": reasons.append("Codex ACK incomplete")
                    validation = safe_record(run_dir / "validation_report.json")
                    if validation.get("scientific_validation_passed") is not True: reasons.append("result audit incomplete")
                    spec = safe_record(run_dir / "spec.json")
                    if spec.get("mode") == "synthetic":
                        archive = safe_record(run_dir / "notification_archive.json")
                        if archive.get("event_id") != event_id or archive.get("archived") is not True: reasons.append("QA evidence not archived")
                        archive_status = "QA_ARCHIVED"
                        archive_time = archive.get("archived_at")
                    else:
                        receipt = safe_record(run_dir / "publish_receipt.json")
                        if receipt.get("verified") is not True or receipt.get("draft_pr") is not True: reasons.append("GitHub archive not verified")
                        archive_status = "GITHUB_VERIFIED" if receipt.get("verified") is True else "UNVERIFIED"
                        archive_time = receipt.get("verified_at")
                    index = read(args.dependency_index) if args.dependency_index and Path(args.dependency_index).is_file() else {}
                    if not args.dependency_index or not Path(args.dependency_index).is_file(): reasons.append("dependency index missing")
                    if event_id in index.get("referenced_event_ids", []): reasons.append("other task dependency")
                    timestamps = [datetime.fromisoformat(str(x).replace("Z", "+00:00")) for x in (win.get("received_at"), codex.get("time"), archive_time) if x]
                    if len(timestamps) != 3: reasons.append("ACK/archive time missing")
                    else:
                        completed = max(timestamps)
                        age = (datetime.now(timezone.utc) - completed).total_seconds()
                        if age < 0: reasons.append("server clock precedes completion")
                        if age < args.retention_days * 86400: reasons.append("retention not elapsed")
                    identities = [(p.stat().st_dev, p.stat().st_ino, p.stat().st_size, p.stat().st_mtime_ns) for p in (event_file, ack_file) if p.is_file()]
                    if not reasons and any(file_in_use(p) for p in (event_file, ack_file) if p.is_file()): reasons.append("file in use")
                    if event_id in tombstones and tombstones[event_id] != (event.get("run_id"), event.get("state")):
                        reasons.append("history collision")
                except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                    reasons.append("invalid or concurrent event: " + type(exc).__name__)
                if reasons:
                    state = ("FAILED" if any("mismatch" in x or "invalid" in x or "symlink" in x for x in reasons) else
                             "ARCHIVED" if reasons == ["retention not elapsed"] else
                             "CONSUMED" if "Windows ACK incomplete" not in reasons and "Codex ACK incomplete" not in reasons and "GitHub archive not verified" in reasons else
                             "USER_CONFIRMED" if "Codex ACK incomplete" in reasons and win.get("status") == "USER_CONFIRMED" else
                             "DISPLAY_REQUESTED" if "Codex ACK incomplete" in reasons and win.get("status") == "DISPLAY_REQUESTED" else
                             "QUEUED")
                    report["retained"].append({"event_id": event_id, "state": state, "reasons": reasons})
                    continue
                if not args.apply:
                    report["retained"].append({"event_id": event_id, "state": "CLEANUP_ELIGIBLE", "reasons": ["dry run; cleanup eligible"]})
                    continue
                # Recheck stable file identities after parsing; Windows writes ACK by rename.
                if (not event_file.is_file() or not ack_file.is_file() or event_file.is_symlink() or ack_file.is_symlink()
                    or identities != [(p.stat().st_dev, p.stat().st_ino, p.stat().st_size, p.stat().st_mtime_ns) for p in (event_file, ack_file)]):
                    report["retained"].append({"event_id": event_id, "reasons": ["files changed before deletion"]})
                    continue
                db.execute("INSERT OR IGNORE INTO cleaned_events VALUES (?,?,?,?,?,?,?,?,?)",
                           (event_id, event["run_id"], event["state"], win["status"], "CONSUMED", archive_status,
                            completed.isoformat(), now(), "all ACK/archive/retention gates passed"))
                db.commit()
                size = event_file.stat().st_size + ack_file.stat().st_size
                event_file.unlink(); ack_file.unlink()
                report["released_bytes"] += size
                report["deleted"].append({"event_id": event_id, "state": "CLEANED", "bytes": size, "files": [event_file.name, ack_file.name]})
            for ack_file in sorted(queue.glob("*.ack.json")):
                event_id = ack_file.name[:-9]
                if (not re.fullmatch(r"[a-f0-9]{24}", event_id) or event_id not in tombstones
                    or (queue / (event_id + ".json")).exists() or ack_file.is_symlink() or not ack_file.is_file()):
                    continue
                if file_in_use(ack_file): continue
                if args.apply:
                    size = ack_file.stat().st_size
                    ack_file.unlink()
                    report["released_bytes"] += size
                    report["deleted"].append({"event_id": event_id, "state": "CLEANED", "bytes": size, "files": [ack_file.name], "reason": "committed tombstone recovery"})
                else:
                    report["retained"].append({"event_id": event_id, "state": "CLEANUP_ELIGIBLE", "reasons": ["orphan ACK after committed cleanup; dry run"]})
            for temp_file in sorted(queue.glob("*.tmp")):
                if not re.fullmatch(r"[a-f0-9]{24}\.ack\.json\.[0-9]+\.tmp", temp_file.name): continue
                if temp_file.is_symlink() or not temp_file.is_file() or file_in_use(temp_file): continue
                age = time.time() - temp_file.stat().st_mtime
                if age < 86400: continue
                if args.apply:
                    size = temp_file.stat().st_size
                    temp_file.unlink()
                    report["released_bytes"] += size
                    report["deleted"].append({"state": "CLEANED", "bytes": size, "files": [temp_file.name], "reason": "stale incomplete ACK temporary"})
                else:
                    report["retained"].append({"state": "CLEANUP_ELIGIBLE", "files": [temp_file.name], "reasons": ["stale temporary; dry run"]})
        finally:
            if db: db.close()
    print(json.dumps(report, ensure_ascii=False))
    return 0


def remote_head(remote, branch):
    proc = subprocess.run(["git", "ls-remote", "--heads", remote, branch], capture_output=True, text=True, timeout=25)
    return proc.stdout.split()[0] if proc.returncode == 0 and proc.stdout.strip() else None


def ref_snapshot_sha(path, branch):
    if not path: return None
    value = read(path)
    return value.get("object", {}).get("sha") if value.get("ref") == "refs/heads/" + branch else None


def cleanup(args):
    run_dir = Path(args.dir).resolve()
    spec = read(run_dir / "spec.json")
    manifest = read(args.manifest)
    terminal = read(run_dir / "terminal_status.json") if (run_dir / "terminal_status.json").is_file() else {}
    validation = read(run_dir / "validation_report.json") if (run_dir / "validation_report.json").is_file() else {}
    receipt = read(run_dir / "publish_receipt.json") if (run_dir / "publish_receipt.json").is_file() else {}
    report = {"time": now(), "dry_run": not args.apply, "deleted": [], "skipped": [], "global_gates": {}}
    gates = report["global_gates"]
    gates["terminal"] = terminal.get("state") in ("SUCCEEDED", "FAILED", "INCOMPLETE", "INTERRUPTED", "TIMED_OUT")
    gates["validation"] = validation.get("scientific_validation_passed") is True
    gates["remote_receipt"] = receipt.get("verified") is True and receipt.get("draft_pr") is True
    gates["dependency_index"] = bool(args.dependency_index and Path(args.dependency_index).is_file())
    gates["formal_delete_disabled"] = spec.get("mode") == "synthetic"
    worker_status = run_dir / "worker" / "worker_status.json"
    gates["no_running_worker"] = not (worker_status.exists() and alive(read(worker_status)))
    try:
        current = ref_snapshot_sha(args.ref_snapshot, receipt["branch"]) if args.ref_snapshot else remote_head(receipt["remote"], receipt["branch"])
        gates["remote_head"] = gates["remote_receipt"] and current == receipt["commit_sha"]
    except (OSError, subprocess.TimeoutExpired, KeyError): gates["remote_head"] = False
    dependencies = read(args.dependency_index) if gates["dependency_index"] else {}
    for relative in manifest.get("relative_files", []):
        p = run_dir / relative
        parts = Path(relative).parts
        reason = None
        if not all(gates.values()): reason = "global gate failed"
        elif not relative_path(relative) or parts[0] not in ("tmp", "cache"): reason = "outside temporary allowlist"
        elif any(run_dir.joinpath(*parts[:i]).is_symlink() for i in range(1, len(parts)+1)): reason = "symlink component"
        elif not p.is_file() or not (p.resolve() == run_dir or run_dir in p.resolve().parents): reason = "absent or outside run"
        elif relative in dependencies.get("referenced_files", []): reason = "dependency index reference"
        elif file_in_use(p): reason = "open file descriptor"
        elif not args.apply: reason = "dry run"
        if reason: report["skipped"].append({"path": relative, "reason": reason})
        else:
            size = p.stat().st_size
            p.unlink()
            report["deleted"].append({"path": relative, "bytes": size, "reason": "allowlisted reproducible temporary"})
    atomic(run_dir / "cleanup_report.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if all(gates.values()) else 1


REQUIRED_ARCHIVE_KINDS = {"code", "config", "task", "log", "smoke", "manifest", "terminal", "raw_metrics", "summary_metrics", "predictions", "validation", "report_zh"}
FORBIDDEN_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf", ".pt", ".pth", ".ckpt", ".safetensors", ".onnx", ".sqlite", ".db", ".zip", ".tar", ".gz", ".parquet", ".key", ".pem"}
SENSITIVE = [re.compile(x, re.I) for x in (r"-----BEGIN (?:RSA|OPENSSH|EC) PRIVATE KEY-----", r"(?:token|api[_-]?key|password|secret)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"/home/[A-Za-z0-9_.-]+/", r"[A-Z]:\\Users\\[^\\]+\\")]


def scan_upload(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 2_000_000 or p.suffix.lower() in FORBIDDEN_EXTENSIONS or p.name.startswith(".env"):
        raise ValueError("forbidden/symlink/oversized upload: " + str(p))
    try: content = p.read_text(encoding="utf-8")
    except UnicodeDecodeError: raise ValueError("binary upload rejected: " + str(p))
    if any(x.search(content) for x in SENSITIVE): raise ValueError("sensitive content detected: " + str(p))
    return content


def archive_paths(spec, run_id, branch):
    if spec["mode"] == "synthetic":
        if not re.fullmatch(r"infrastructure/researchops-qa-archive-[a-z0-9_-]+", branch):
            raise ValueError("QA archive branch name invalid")
        prefix = f"00_management/audits/researchops_qa_archive/{run_id}/"
        inventory = prefix + "artifact_inventory.csv"
    else:
        if not re.fullmatch(r"experiments/[a-z0-9_/-]+", branch):
            raise ValueError("research archive branch name invalid")
        prefix = f"04_experiments/{spec['project_name']}/"
        inventory = prefix + f"runs/{run_id}/artifact_inventory.csv"
    return prefix, inventory


def publish_prepare(args):
    run_dir = Path(args.dir)
    spec = read(run_dir / "spec.json")
    archive = read(args.manifest)
    files = archive.get("files", [])
    kinds = {x.get("kind") for x in files}
    if not REQUIRED_ARCHIVE_KINDS <= kinds: raise ValueError("missing required archive kinds: " + ", ".join(sorted(REQUIRED_ARCHIVE_KINDS-kinds)))
    prefix, inventory_rel = archive_paths(spec, run_dir.name, args.branch)
    checkout = Path(args.checkout)
    if not (checkout / ".git").exists(): raise ValueError("isolated checkout required")
    if subprocess.run(["git", "status", "--porcelain"], cwd=checkout, capture_output=True, text=True).stdout.strip(): raise ValueError("archive checkout must be clean")
    inventory = []
    scanned = []
    for item in files:
        source = Path(item["source"])
        dest = item["destination"]
        if not relative_path(dest) or not dest.startswith(prefix) or item["kind"] not in REQUIRED_ARCHIVE_KINDS: raise ValueError("invalid archive destination/kind")
        content = scan_upload(source)
        target = checkout / dest
        if target.exists(): raise ValueError("archive destination exists")
        scanned.append((item, source, dest, content))
    for item, source, dest, content in scanned:
        target = checkout / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        inventory.append({"kind": item["kind"], "destination": dest, "sha256": digest(target), "bytes": target.stat().st_size})
    inventory_path = checkout / inventory_rel
    if inventory_path.exists(): raise ValueError("inventory collision")
    inventory_path.parent.mkdir(parents=True, exist_ok=True)
    with inventory_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=("kind", "destination", "sha256", "bytes"))
        writer.writeheader(); writer.writerows(inventory)
    subprocess.run(["git", "checkout", "-b", args.branch], cwd=checkout, check=True, capture_output=True)
    subprocess.run(["git", "add", "--", prefix], cwd=checkout, check=True)
    subprocess.run(["git", "commit", "-m", "Archive synthetic ResearchOps V1.1 QA [skip ci]"], cwd=checkout, check=True, capture_output=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    push = subprocess.run(["git", "push", args.remote, f"HEAD:refs/heads/{args.branch}"], cwd=checkout, capture_output=True, text=True, timeout=90)
    if push.returncode and remote_head(args.remote, args.branch) != sha: raise ValueError("archive push uncertain; use publish --recover after remote ref inspection: " + push.stderr[-400:])
    if remote_head(args.remote, args.branch) != sha: raise ValueError("archive remote SHA mismatch")
    atomic(run_dir / "publish_pending.json", {"remote": args.remote, "branch": args.branch, "base": args.base, "commit_sha": sha, "files": inventory,
                                              "inventory_path": str(inventory_path.relative_to(checkout)), "pushed_at": now(), "draft_pr_required": True})
    print(json.dumps({"branch": args.branch, "commit_sha": sha, "files": len(inventory), "next": "create Draft PR, then publish --verify with PR snapshot"}))
    return 0


def publish_recover(args):
    run_dir = Path(args.dir)
    spec = read(run_dir / "spec.json")
    checkout = Path(args.checkout)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=checkout, text=True).strip()
    if branch != args.branch or ref_snapshot_sha(args.ref_snapshot, branch) != sha:
        raise ValueError("branch/ref snapshot mismatch; cannot recover archive push")
    _, inventory_rel = archive_paths(spec, run_dir.name, branch)
    inventory_path = Path(inventory_rel)
    with (checkout / inventory_path).open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or {x["kind"] for x in rows} < REQUIRED_ARCHIVE_KINDS:
        raise ValueError("archive inventory incomplete")
    for item in rows:
        content = subprocess.check_output(["git", "show", f"{sha}:{item['destination']}"], cwd=checkout)
        if hashlib.sha256(content).hexdigest() != item["sha256"]: raise ValueError("archive source hash mismatch")
    pending = {"remote": args.remote, "branch": branch, "base": args.base, "commit_sha": sha, "files": rows,
               "inventory_path": str(inventory_path), "pushed_at": now(), "draft_pr_required": True, "recovered_after_ambiguous_push": True}
    atomic(run_dir / "publish_pending.json", pending)
    print(json.dumps({"recovered": True, "branch": branch, "sha": sha, "files": len(rows)}))
    return 0


def publish_verify(args):
    run_dir = Path(args.dir)
    pending = read(run_dir / "publish_pending.json")
    pr = read(args.pr_snapshot)
    if pr.get("draft") is not True or pr.get("state") != "open" or pr.get("head", {}).get("sha") != pending["commit_sha"] or pr.get("head", {}).get("ref") != pending["branch"]:
        raise ValueError("Draft PR snapshot mismatch")
    current = ref_snapshot_sha(args.ref_snapshot, pending["branch"]) if args.ref_snapshot else remote_head(pending["remote"], pending["branch"])
    if current != pending["commit_sha"]: raise ValueError("remote SHA mismatch")
    checkout = Path(args.checkout)
    for item in pending["files"]:
        content = subprocess.check_output(["git", "show", f"{pending['commit_sha']}:{item['destination']}"], cwd=checkout)
        if hashlib.sha256(content).hexdigest() != item["sha256"]: raise ValueError("archive file hash mismatch")
    inventory_content = subprocess.check_output(["git", "show", f"{pending['commit_sha']}:{pending['inventory_path']}"], cwd=checkout)
    if not inventory_content: raise ValueError("remote inventory empty")
    receipt = {"verified": True, "draft_pr": True, "pr_number": pr["number"], "pr_url": pr["html_url"],
               "remote": pending["remote"], "branch": pending["branch"], "commit_sha": pending["commit_sha"],
               "file_count": len(pending["files"]), "verified_at": now()}
    atomic(run_dir / "publish_receipt.json", receipt)
    spec = read(run_dir / "spec.json")
    destinations = spec.get("notifications", {})
    if destinations.get("windows_queue") and destinations.get("maintenance_config"):
        notify(argparse.Namespace(dir=str(run_dir), windows_queue=destinations["windows_queue"], codex_thread=None,
                                  resume=False, maintenance_config=destinations["maintenance_config"]))
    print(json.dumps(receipt, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("preflight", "smoke", "launch", "status", "validate", "notify", "ack", "publish", "cleanup", "notification-maintain", "_worker"):
        p = commands.add_parser(name)
        if name in ("preflight", "smoke", "launch"): p.add_argument("--spec", required=True)
        if name in ("smoke", "launch"): p.add_argument("--preflight", required=True)
        if name == "preflight": p.add_argument("--output", required=True)
        if name == "launch":
            p.add_argument("--smoke", required=True); p.add_argument("--run-id", required=True)
            p.add_argument("--health-seconds", type=float, default=10); p.add_argument("--health-grace-seconds", type=float, default=.5)
        if name in ("smoke", "launch", "status", "validate", "notify", "ack", "publish", "cleanup", "_worker"): p.add_argument("--dir", required=True)
        if name == "notify":
            p.add_argument("--windows-queue"); p.add_argument("--codex-thread"); p.add_argument("--resume", action="store_true")
            p.add_argument("--maintenance-config")
        if name == "ack":
            p.add_argument("--channel", required=True); p.add_argument("--event-id", required=True)
        if name == "cleanup":
            p.add_argument("--manifest", required=True); p.add_argument("--dependency-index", required=True); p.add_argument("--apply", action="store_true")
            p.add_argument("--ref-snapshot")
        if name == "notification-maintain":
            p.add_argument("--queue", required=True); p.add_argument("--run-root", required=True)
            p.add_argument("--dependency-index", required=True); p.add_argument("--retention-days", type=float, default=7)
            p.add_argument("--apply", action="store_true")
        if name == "publish":
            p.add_argument("--manifest"); p.add_argument("--checkout", required=True); p.add_argument("--remote"); p.add_argument("--branch"); p.add_argument("--base", default="main")
            p.add_argument("--verify", action="store_true"); p.add_argument("--recover", action="store_true")
            p.add_argument("--pr-snapshot"); p.add_argument("--ref-snapshot")
    args = parser.parse_args()
    try:
        if args.command == "preflight": return preflight(args)
        if args.command == "smoke": return smoke(args)
        if args.command == "launch": return launch(args)
        if args.command == "status": return status(args)
        if args.command == "validate": return validate(args)
        if args.command == "notify": return notify(args)
        if args.command == "ack": return ack(args)
        if args.command == "cleanup": return cleanup(args)
        if args.command == "notification-maintain": return notification_maintain(args)
        if args.command == "publish":
            if args.recover:
                if not args.remote or not args.branch or not args.ref_snapshot: raise ValueError("--remote/--branch/--ref-snapshot required for recovery")
                return publish_recover(args)
            if args.verify:
                if not args.pr_snapshot: raise ValueError("--pr-snapshot required")
                return publish_verify(args)
            if not args.manifest or not args.remote or not args.branch: raise ValueError("--manifest/--remote/--branch required")
            return publish_prepare(args)
        if args.command == "_worker": return worker(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError, subprocess.TimeoutExpired, json.JSONDecodeError, sqlite3.Error) as exc:
        print("ResearchOps error: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__": sys.exit(main())
