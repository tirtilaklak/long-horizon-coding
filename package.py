"""Build the release ZIP from a verified checkout. Never refresh a release pin."""

import argparse
from pathlib import Path
import zipfile

import verify

ROOT = verify.ROOT
NAME = f"swe-ci-test-transitions-{verify.VERSION}.zip"


def payload():
    members = {
        # The data card moves from docs/ to the archive root.
        "README.md": (ROOT / "docs/dataset.md").read_bytes().replace(b"](../", b"]("),
        "fields.md": (ROOT / "docs/fields.md").read_bytes(),
    }
    for path in ["inputs.json", "LICENSE", "verify.py", "supplement/raw_counts.csv"]:
        members[path] = (ROOT / path).read_bytes()
    for name in verify.TABLES:
        members["results/" + name] = (ROOT / "results" / name).read_bytes()
    members["checksums.sha256"] = "".join(
        f"{verify.sha(data)}  {name}\n" for name, data in sorted(members.items())
    ).encode()
    return members


def build(dest):
    verify.check()
    members = payload()
    if verify.fingerprint(members["checksums.sha256"]) != verify.DATASET_PIN:
        raise ValueError("distribution manifest differs from the release pin")
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / NAME
    with zipfile.ZipFile(target, "w") as archive:
        for path, content in sorted(members.items()):
            info = zipfile.ZipInfo(path, date_time=(2026, 12, 26, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    digest = f"{verify.sha(target.read_bytes())}  {NAME}\n"
    (dest / (NAME + ".sha256")).write_bytes(digest.encode())
    print(digest, end="")
    return target


def unpack_checked(target, dest):
    """Reject any duplicate, extra or altered member before writing a file."""
    wanted = payload()
    with zipfile.ZipFile(target) as archive:
        if sorted(archive.namelist()) != sorted(wanted):
            raise ValueError("missing, duplicate or unexpected ZIP member")
        for name, data in wanted.items():
            if archive.read(name) != data:
                raise ValueError(f"changed ZIP member {name}")
    dest.mkdir(parents=True, exist_ok=False)
    for name, data in wanted.items():
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--unpack", type=Path, help="Inspect and unpack to a new directory")
    args = parser.parse_args()
    path = build(args.output)
    if args.unpack:
        unpack_checked(path, args.unpack)
