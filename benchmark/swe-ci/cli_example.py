"""Run SWE-CI's actual CLI on two valid inputs and one malformed input."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path("src").resolve()
if not (SOURCE / "swe_ci/summarize.py").is_file():
    raise SystemExit("Run this example from a SWE-CI checkout with the dependencies installed.")

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "metadata").mkdir()
    (root / "metadata/default.csv").write_text("task_id\na\nbad\nc\n", encoding="utf-8")
    for task_id, content in {
        "a": '{"gap":1,"pytest":{"passed":1}}\n{"gap":0,"pytest":{"passed":2}}\n',
        "bad": "{",
        "c": '{"gap":1,"pytest":{"passed":1}}\n{"gap":2,"pytest":{}}\n',
    }.items():
        folder = root / "experiments/run" / task_id
        folder.mkdir(parents=True)
        (folder / "iteration.jsonl").write_text(content, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "swe_ci.summarize",
         "--docker.storage_disk", "offline", "--experiment_name", "run",
         "--save_root_dir", ".", "--splitting", "default", "--evolve.max_epoch", "2"],
        cwd=root,
        env={**os.environ, "PYTHONPATH": str(SOURCE), "COLUMNS": "120", "NO_COLOR": "1"},
        text=True, capture_output=True, check=True,
    )
    lines = result.stdout.splitlines()
    for n, line in enumerate(lines):
        if "bad/iteration.jsonl" in line:
            print("\n".join(lines[n:]))
            break
    else:
        raise SystemExit("The expected diagnostic was absent.")
