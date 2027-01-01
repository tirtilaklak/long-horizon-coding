"""Pair each archived stop-policy selection with first-edit inspection."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from stopping_check import choices, packets, name, check_plan, ARMS, FORMS, MODELS, MODES

check_plan()
keys = dict(packets())
for mode in MODES:
    for arm in ARMS:
        for model in MODELS:
            selected = {}
            baseline = None
            for form in FORMS:
                stem = name(mode, arm, form)
                prompt, key = keys[stem]
                if (here / "stopping" / (stem + ".txt")).read_bytes() != prompt:
                    raise ValueError("Changed presentation")
                text = (here / "stopping" / f"{stem}-{model}.txt").read_bytes()
                counts, rows = choices(key, text)
                if any(counts[k] for k in ("malformed", "extra_choices", "invalid_cases")):
                    raise ValueError("Incomplete or invalid reply")
                first = {t for t, r in rows.items() if r["first"]}
                chosen = {t for t, r in rows.items() if r["model"]}
                if len(chosen) != counts["hits"] or len(first) != (9 if mode == "TDD" else 8):
                    raise ValueError("Unexpected first-edit or model total")
                current = {t: (r["affected"], r["first"]) for t, r in rows.items()}
                if baseline is None:
                    baseline = current
                if current != baseline or sum(r[0] for r in current.values()) != (13 if mode == "TDD" else 14):
                    raise ValueError("Inconsistent histories, outcomes or control across forms")
                selected[form] = chosen
                print(mode, arm, model, form, "both, first only, model only:",
                      len(chosen & first), len(first - chosen), len(chosen - first))
            if mode == "TDD" and arm == "informed":
                observed = [(len(s & first), len(first - s), len(s - first)) for s in selected.values()]
                expected = [(4, 5, 3), (8, 1, 2)] if model == "terra" else [(4, 5, 3)] * 2
                if observed != expected or len((selected["a"] & selected["b"]) - first) != (1 if model == "terra" else 3):
                    raise ValueError("Changed paired results")
            print("Model-only histories recovered on BOTH forms:",
                  len((selected["a"] & selected["b"]) - first))
