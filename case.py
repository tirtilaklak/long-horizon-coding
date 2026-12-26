"""Print the exact two changes behind Table 1 using the archived reports."""

import gzip, json, sys
from pathlib import Path

TASK = "amaranth-lang__amaranth__46e0a0__a4402b"


def show(root):
    path = root / "claude-opus-4.6" / (TASK + ".json.gz")
    with gzip.open(path) as f:
        d = json.load(f)
    group = [d["Iter_" + n] for n in ("02", "03", "04")]
    a, b, c = [r["tests"] for r in group]
    if not a.keys() == b.keys() == c.keys() or len(a) != 744:
        raise ValueError("Unexpected roster")
    changes = sorted(k for k in a if a[k] != b[k])
    if len(changes) != 2:
        raise ValueError("Expected two IDs")
    print("Step                                02   03   04")
    for field in ("passed", "failed"):
        print(f"{field:34}", *(str(r["summary"][field]).rjust(4) for r in group))
    for k in changes:
        file = k.split("::", 1)[0]
        if len({r["files"][file] for r in group + [d["target"]]}) != 1:
            raise ValueError("File changed")
        print(k, " ".join(r["tests"][k] for r in group))


if __name__ == "__main__":
    show(Path(sys.argv[1]))
