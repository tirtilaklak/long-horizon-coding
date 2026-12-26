"""Fetch one fixed cohort with checked byte ranges and a final SHA-256 check."""

import concurrent.futures, hashlib, sys, time, urllib.request
from pathlib import Path
from scan import BASE, MANIFEST


def fetch(root, name, meta):
    path = root / name

    def verified(p):
        with p.open("rb") as f:
            return (
                p.stat().st_size == meta["bytes"]
                and hashlib.file_digest(f, "sha256").hexdigest() == meta["sha256"]
            )

    if path.exists():
        if verified(path):
            return
        raise FileExistsError(f"Wrong hash, move existing file: {path}")
    size = meta["bytes"]
    part = path.with_suffix(".part")
    with part.open("wb") as f:
        f.truncate(size)
    step = 32_000_000

    def download(lo):
        hi = min(lo + step, size) - 1
        req = urllib.request.Request(BASE + name, headers={"Range": f"bytes={lo}-{hi}"})
        for attempt in range(5):
            try:
                with (
                    urllib.request.urlopen(req, timeout=120) as r,
                    part.open("r+b") as f,
                ):
                    if (
                        r.status != 206
                        or r.headers.get("Content-Range") != f"bytes {lo}-{hi}/{size}"
                    ):
                        raise ValueError("Unexpected response to range request")
                    f.seek(lo)
                    while chunk := r.read(262144):
                        if f.tell() + len(chunk) > hi + 1:
                            raise ValueError("Range overflow")
                        f.write(chunk)
                    if f.tell() != hi + 1:
                        raise OSError("Short response")
                return
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(2**attempt)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, range(0, size, step)))
    if not verified(part):
        raise ValueError("Digest mismatch")
    part.rename(path)
    print("Verified", path, flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    for name, meta in MANIFEST.items():
        fetch(root, name, meta)
