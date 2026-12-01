#!/usr/bin/env python3
"""End-to-end CPU-only tests; writes evidence under a caller-selected scratch root."""
import json
from pathlib import Path
import subprocess
import sys
import time

TOOL = Path(__file__).with_name("researchops.py")


def call(*args, ok=True):
    p = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True)
    if ok and p.returncode:
        raise AssertionError((p.args, p.returncode, p.stdout, p.stderr))
    return p


def case(root, name, program, expected, timeout):
    folder = root / name
    folder.mkdir()
    run = folder / ("qa_" + name)
    spec = folder / "spec.json"
    spec.write_text(json.dumps({"command": [sys.executable, "-c", program, str(run)],
        "smoke_command": [sys.executable, "-c", "print('pipeline sample parsed')"],
        "cwd": str(folder), "timeout_seconds": timeout, "expected_outputs": expected,
        "startup_marker": "started.txt" if name == "success" else None,
        "notifications": {"windows_queue": str(root / "windows_queue")}}), encoding="utf-8")
    pf = folder / "preflight.json"
    smoke = folder / "smoke"
    call("preflight", "--spec", spec, "--output", pf)
    call("smoke", "--spec", spec, "--preflight", pf, "--dir", smoke)
    launched = call("launch", "--spec", spec, "--preflight", pf, "--smoke", smoke / "smoke_test.json", "--dir", run, "--run-id", run.name)
    if name == "success":
        assert json.loads(launched.stdout)["startup_health_passed"] is True
        assert not (run / "terminal_status.json").exists(), "worker did not outlive launch subprocess"
    deadline = time.monotonic() + timeout + 12
    while not (run / "terminal_status.json").exists() and time.monotonic() < deadline:
        time.sleep(.2)
    assert (run / "terminal_status.json").exists(), name
    return run, json.loads((run / "terminal_status.json").read_text())


def main(root):
    root.mkdir(parents=True, exist_ok=False)
    success, success_result = case(root, "success", "from pathlib import Path; import sys,time; Path(sys.argv[1],'started.txt').write_text('first sample complete'); time.sleep(2); Path(sys.argv[1],'result.txt').write_text('one valid sample')", ["result.txt"], 10)
    failure, failure_result = case(root, "failure", "import sys; sys.exit(7)", [], 10)
    timeout, timeout_result = case(root, "timeout", "import time; time.sleep(4)", [], 1)
    assert [success_result["state"], failure_result["state"], timeout_result["state"]] == ["SUCCEEDED", "FAILED", "TIMED_OUT"]
    queue = root / "windows_queue"
    call("notify", "--dir", success, "--windows-queue", queue)
    call("notify", "--dir", success, "--windows-queue", queue)
    assert len(list(queue.glob("*.json"))) == 3
    outside = root / "protected.txt"
    outside.write_text("retain")
    (success / "tmp").mkdir()
    target = success / "tmp" / "temporary.txt"
    target.write_text("rebuildable")
    link = success / "outside-link"
    link.symlink_to(outside)
    manifest = success / "cleanup_allowlist.json"
    manifest.write_text(json.dumps({"relative_files": ["tmp/temporary.txt", "outside-link", "../protected.txt", "result.txt"]}))
    call("cleanup", "--dir", success, "--manifest", manifest, "--apply")
    assert not target.exists() and link.is_symlink() and outside.read_text() == "retain"
    call("publish", "--dir", success)
    evidence = {"success": success_result, "failure": failure_result, "timeout": timeout_result,
                "notification_queue_files": len(list(queue.glob("*.json"))),
                "cleanup": json.loads((success / "cleanup_report.json").read_text()),
                "disconnected_shell": "launch subprocess exited before two-second worker finished"}
    (root / "qa_summary.json").write_text(json.dumps(evidence, indent=2))
    print(json.dumps({"root": str(root), "states": [success_result["state"], failure_result["state"], timeout_result["state"]], "queue_files": 3}))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
