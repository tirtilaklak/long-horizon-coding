"""Check both distributions and prove that renewed local hashes cannot hide damage."""
from pathlib import Path
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

import package
import verify


def alter(path, case):
    if case == "summary":
        path.write_text("{}\n")
        return
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    fields = list(rows[0])
    first = rows[0]
    if case == "predecessor":
        first["before"] = "Iter_99"
    elif case == "counts":
        first.update(passes_before=9999, passes_after=1)
    elif case == "omissions":
        rows.clear()
    elif case == "attempt":
        first["counts"] += " 400"
    elif case == "raw":
        first.update(raw_monotone=0, raw_rising=0)
    else:
        raise ValueError(case)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class Release(unittest.TestCase):
    def test_checkout_and_unpacked_zip(self):
        cases = [
            ("predecessor", "witnesses.csv", "consecutive observed attempts"),
            ("counts", "witnesses.csv", "pass totals disagree"),
            ("summary", "summary.json", "summary group inventory"),
            ("omissions", "leave_one_out.csv", "missing omission rows"),
            ("attempt", "runs.csv", "length disagrees"),
            ("raw", "runs.csv", "raw_monotone flag"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            archive = package.build(root)
            package.unpack_checked(archive, root / "dataset")
            checkout = root / "checkout"
            for line in (verify.ROOT / "checksums.sha256").read_text().splitlines():
                name = line.split("  ", 1)[1]
                (checkout / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(verify.ROOT / name, checkout / name)
            shutil.copyfile(verify.ROOT / "checksums.sha256", checkout / "checksums.sha256")
            for dest in (checkout, root / "dataset"):
                def run():
                    return subprocess.run([sys.executable, "-OB", "verify.py"], cwd=dest,
                                          capture_output=True, text=True, timeout=30)
                result = run()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("155 unassessed", result.stdout)
                sums = dest / "checksums.sha256"
                original = sums.read_bytes()
                for case, filename, reason in cases:
                    path = dest / "results" / filename
                    data = path.read_bytes()
                    alter(path, case)
                    for renew in (False, True):
                        with self.subTest(bundle=dest.name, case=case, renewed=renew):
                            if renew:
                                sums.write_bytes(original.replace(verify.sha(data).encode(),
                                                                  verify.sha(path.read_bytes()).encode()))
                            r = run()
                            self.assertEqual(r.returncode, 1)
                            self.assertIn("Integrity failed: ", r.stderr)
                            self.assertIn("release pin" if renew else "SHA-256 mismatch", r.stderr)
                            self.assertIn("Content failed: ", r.stderr)
                            self.assertIn(reason, r.stderr)
                            self.assertNotIn("Traceback", r.stderr)
                            self.assertFalse(r.stdout)
                    path.write_bytes(data)
                    sums.write_bytes(original)

    def test_zip_inventory(self):
        members = package.payload()
        with tempfile.TemporaryDirectory() as tmp:
            for case in ("extra", "missing", "duplicate", "changed"):
                path = Path(tmp) / (case + ".zip")
                with warnings.catch_warnings(), zipfile.ZipFile(path, "w") as out:
                    warnings.simplefilter("ignore", UserWarning)
                    for name, data in members.items():
                        if case == "missing" and name == "results/runs.csv":
                            continue
                        out.writestr(name, data if case != "changed" else b"?")
                    if case in {"extra", "duplicate"}:
                        out.writestr("results/runs.csv" if case == "duplicate" else "extra", b"x")
                with self.subTest(case=case), self.assertRaisesRegex(ValueError, "ZIP member"):
                    package.unpack_checked(path, Path(tmp) / "extract")

    def test_missing_extra_and_duplicate_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            manifest = root / "checksums.sha256"
            lines = (verify.ROOT / "checksums.sha256").read_text().splitlines(keepends=True)
            for change in [lines[1:], lines+[lines[0]], lines+["0"*64+"  results/extra.csv\n"]]:
                manifest.write_text("".join(change))
                with self.assertRaisesRegex(ValueError, "duplicate|release pin"):
                    verify.integrity(root)

    def test_malformed_ledger_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package.unpack_checked(package.build(root), root / "release")
            target = root / "release"
            folder = target / "results"
            extra = folder / "other.csv"
            extra.write_text("extra")
            with self.assertRaisesRegex(ValueError, "inventory mismatch"):
                verify.content(target)
            extra.unlink()
            for filename, old, new, error in [
                ("runs.csv", "model,task", "model,model", "header"),
                ("runs.csv", ",,,,,,,,,,,,,", ",0,,,,,,,,,,,,", "unassessed"),
                ("summary.json", '"zrr_losses": 71', '"zrr_losses": 72', "wrong summary"),
                ("summary.json", '"zrr_losses": 71', '"zrr_losses": 71,"zrr_losses": 71', "duplicate JSON"),
                ("witnesses.csv", ",314,315,", ",0314,315,", "invalid integer"),
            ]:
                p = folder / filename
                data = p.read_text()
                self.assertIn(old, data)
                p.write_text(data.replace(old, new, 1))
                with self.subTest(file=filename, error=error), self.assertRaisesRegex(ValueError, error):
                    verify.content(target)
                p.write_text(data)

    def test_ledger_joins_and_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package.unpack_checked(package.build(root), root / "release")
            target = root / "release"
            for file, column, new, reason in [
                ("runs", "repository", "", "run repository"),
                ("runs", "raw_rising", "2", "invalid flag"),
                ("runs", "model", "other", "cross-product"),
                ("runs", "increasing", "0", "increasing disagrees"),
                ("runs", "unrecovered", "1", "unrecovered disagrees"),
                ("witnesses", "task", "other", "unknown run"),
                ("witnesses", "repository", "other", "witness repository"),
                ("witnesses", "id_sha256", "bad", "invalid id_sha256"),
                ("witnesses", "tree_match", "9", "invalid flag"),
                ("leave_one_out", "omitted", "other", "unknown omission"),
                ("leave_one_out", "strict", "0", "omission totals"),
            ]:
                path = target / "results" / (file + ".csv")
                original = path.read_bytes()
                with path.open(newline="") as handle:
                    rows = list(csv.DictReader(handle))
                rows[0][column] = new
                with path.open("w", newline="") as handle:
                    writer = csv.DictWriter(handle, list(rows[0]), lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(rows)
                with self.subTest(file=file, column=column), self.assertRaisesRegex(ValueError, reason):
                    verify.content(target)
                path.write_bytes(original)

    def test_repeated_id_must_have_one_endpoint_history(self):
        path = verify.ROOT / "results/witnesses.csv"
        groups = {}
        for event in verify.read(path, verify.EVENT):
            groups.setdefault((verify.key(event), event["id_sha256"]), []).append(event)
        events = next(pair[:2] for pair in groups.values() if len(pair) > 1)
        runs = verify.indexed(verify.read(verify.ROOT / "results/runs.csv", verify.RUN))
        run = runs[verify.key(events[0])]
        run.update(zero=1, attempts=int(run["attempts"]), counts=list(map(int, run["counts"].split())))
        events[1]["final_pass"] = str(1-int(events[0]["final_pass"]))
        with self.assertRaisesRegex(ValueError, "inconsistent repeated ID"):
            verify.check_events(run, events)
