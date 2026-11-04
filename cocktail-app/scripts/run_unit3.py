"""Run the workshop suite with isolated data and retain console evidence."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]


def test_python():
    candidates = [ROOT / "backend/venv/Scripts/python.exe", ROOT / "backend/venv/bin/python"]
    return str(next((candidate for candidate in candidates if candidate.is_file()), Path(sys.executable)))


def xml_count(path):
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    return {key: sum(int(suite.get(key, 0)) for suite in suites)
            for key in ("tests", "failures", "errors", "skipped")}


def run_stage(name, command, cwd, env, log):
    started = time.perf_counter()
    heading = "\n=== " + name + " ===\n"
    print(heading, end="", flush=True)
    log.write(heading)
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    output = []
    for line in process.stdout:
        print(line, end="", flush=True)
        log.write(line.replace(str(ROOT), "<project>"))
        output.append(line)
    code = process.wait()
    elapsed = round(time.perf_counter() - started, 3)
    footer = f"Exit code: {code}; wall time: {elapsed:.3f} s\n"
    print(footer, end="", flush=True)
    log.write(footer)
    return {"stage": name, "exit_code": code, "wall_seconds": elapsed}, "".join(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Measure the existing unittest and Jest suites")
    parser.add_argument("--repeat", type=int, default=1, help="Run independent full cycles (default 1)")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs/unidad3/evidencias")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be at least 1")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        parser.error("npm was not found. Install Node.js and run npm ci inside frontend first.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    mode = "baseline" if args.baseline else "suite"
    summary = {"mode": mode, "platform": platform.system(), "runs": []}
    failed = False
    for cycle in range(1, args.repeat + 1):
        with tempfile.TemporaryDirectory(prefix="grillo-unit3-") as temporary:
            temporary = Path(temporary)
            # Override before Python imports app.main, whose factory applies migrations.
            env = {**os.environ, "SECRET_KEY": "unit3-only-isolated-key-at-least-32-characters",
                   "DATABASE_URL": "sqlite:///" + (temporary / "application.sqlite").as_posix(),
                   "UPLOAD_DIR": str(temporary / "uploads"), "ENVIRONMENT": "test",
                   "WOMPI_PUBLIC_KEY": "", "WOMPI_INTEGRITY_SECRET": "", "WOMPI_EVENTS_SECRET": "",
                   "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "CI": "true", "FORCE_COLOR": "0"}
            stages = []
            with (args.output_dir / f"{mode}-{cycle}.txt").open("w", encoding="utf-8") as log:
                version = subprocess.check_output([test_python(), "--version"], text=True).strip()
                log.write(f"Mode: {mode}; cycle: {cycle}; {version}; OS: {platform.system()}\n")
                xml_path = temporary / "backend.xml"
                backend_command = ([test_python(), "-m", "unittest", "discover", "-s", "tests", "-v"]
                                   if args.baseline else
                                   [test_python(), "-m", "pytest", "tests", "-v", "-p", "no:cacheprovider",
                                    "--junitxml", str(xml_path)])
                result, output = run_stage("backend", backend_command, ROOT / "backend", env, log)
                if args.baseline:
                    match = re.search(r"Ran (\d+) tests? in ([\d.]+)s", output)
                    if match:
                        result.update(tests=int(match[1]), reported_seconds=float(match[2]))
                elif xml_path.exists():
                    result.update(xml_count(xml_path))
                stages.append(result)
                jest_json = temporary / "jest.json"
                result, _ = run_stage("frontend", [npm, "test", "--", "--watchAll=false", "--runInBand",
                                                   "--json", "--outputFile=" + str(jest_json)],
                                      ROOT / "frontend", env, log)
                if jest_json.exists():
                    data = json.loads(jest_json.read_text(encoding="utf-8"))
                    result.update(tests=data["numTotalTests"], failures=data["numFailedTests"],
                                  passed=data["numPassedTests"], skipped=data["numPendingTests"])
                stages.append(result)
                if not args.baseline:
                    xml_path = temporary / "citasalud.xml"
                    result, _ = run_stage("citasalud example", [test_python(), "-m", "pytest",
                        "docs/unidad3/ejemplo_citasalud", "-v", "-p", "no:cacheprovider", "--junitxml", str(xml_path)],
                        ROOT, env, log)
                    if xml_path.exists():
                        result.update(xml_count(xml_path))
                    stages.append(result)
                status = "FAIL" if any(stage["exit_code"] for stage in stages) else "PASS"
                total = sum(stage.get("tests", 0) for stage in stages)
                log.write(f"\nRESULT: {status}; {total} tests; cycle {cycle}\n")
                print(f"\nRESULT: {status}; {total} tests; cycle {cycle}", flush=True)
                failed |= status == "FAIL"
                summary["runs"].append({"cycle": cycle, "status": status, "tests": total, "stages": stages})
    (args.output_dir / f"{mode}-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
