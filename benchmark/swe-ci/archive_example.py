"""Run the transition CLI on one example from the public SWE-CI archive."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

MODEL = "claude-opus-4.6"
TASK = "amaranth-lang__amaranth__46e0a0__a4402b"
DIGEST = "c7636e4348a8d0a29f8c7ccffef4270b0f0c4b84bbc4abd0e9909fb18e833106"
SOURCE = Path("src").resolve()

if len(sys.argv) != 2 or not (SOURCE / "swe_ci/transitions.py").exists():
    raise SystemExit("Run in the patched checkout with claude-opus-4.6.tar.zst as the only argument.")
archive = Path(sys.argv[1]).resolve()
with archive.open("rb") as handle:
    if hashlib.file_digest(handle, "sha256").hexdigest() != DIGEST:
        raise SystemExit("Unexpected archive digest")
with tempfile.TemporaryDirectory() as d:
    paths = []
    for step in ["Iter_02", "Iter_03", "target", "Iter_04"]:
        path = Path(d) / (step + ".json")
        with path.open("wb") as output:
            subprocess.run(
                ["tar", "--zstd", "-xOf", str(archive), f"{MODEL}/{TASK}/{step}/test_report.json"],
                stdout=output, check=True,
            )
        paths.append(str(path))
    first, second, target, final = paths
    result = subprocess.check_output(
        [sys.executable, "-m", "swe_ci.transitions", first, second,
         "--target", target, "--final", final],
        env={**os.environ, "PYTHONPATH": str(SOURCE)}, text=True,
    )
    data = json.loads(result)
    expected = hashlib.sha256(
        b"tests/test_hdl_ast.py::SignalTestCase::test_reset_shape_castable_const"
    ).hexdigest()
    if data["failed_id_sha256"] != [expected] or data["final_passes"] != 1:
        raise SystemExit("The recorded transition was not reproduced")
    print(result, end="")
