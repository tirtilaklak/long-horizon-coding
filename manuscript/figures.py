"""Produce the two-panel history figure and verify the additional analyses."""

import collections as co
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
root = BASE.parent
if not __debug__:
    raise SystemExit("Assertions must be enabled")


def rows(name):
    with (root / "results" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["model"], r["task"]


runs = rows("runs.csv")
events = rows("witnesses.csv")
eligible = {key(r): r for r in runs if r["zero"] == "1"}
affected = {key(r) for r in events}
assert (len(runs), len(eligible), len(affected), len(events)) == (500, 345, 75, 322)
assert {key(r) for r in runs if r["strict"] == "1"} == affected
assert all(not x["strict"] for x in runs if x["zero"] == "0")
pairs = {(key(e), e["before"], e["after"]) for e in events}
ids = {
    (key(e), e["id_sha256"]): (int(e["initial_pass"]), int(e["final_pass"]))
    for e in events
}
assert all(
    ids[key(e), e["id_sha256"]] == (int(e["initial_pass"]), int(e["final_pass"]))
    for e in events
)
assert (len(pairs), len(ids)) == (145, 246)
assert len({k for (k, h), (i, f) in ids.items() if not f}) == 2
assert len({k for (k, h), (i, f) in ids.items() if i and not f}) == 1
assert sum(1 for r in eligible.values() if int(r["stable_pairs"]) == 0) == 14
assert sum(1 for r in eligible.values() if r["stable_pairs"] != r["paired"]) == 51
assert (
    sum(
        1
        for r in eligible.values()
        if r["stable_pairs"] != r["paired"] and r["strict"] == "1"
    )
    == 12
)
assert co.Counter(
    (int(i["increasing"]) > 0, int(i["flat"]) > 0) for i in eligible.values()
) == {(False, False): 270, (True, False): 61, (True, True): 10, (False, True): 4}
assert (
    sum(
        int(r["strict"])
        for r in eligible.values()
        if r["raw_rising"] == "1" and r["reference_path"] == "1"
    )
    == 42
)
assert (
    sum(
        r["raw_rising"] == "1" and r["reference_path"] == "1" for r in eligible.values()
    )
    == 239
)
assert (
    sum(r["raw_rising"] == "1" and r["attempts"] != "1" for r in eligible.values())
    == 186
)
assert co.Counter(co.Counter(k[1] for k in affected).values()) == {
    1: 22,
    2: 8,
    3: 7,
    4: 4,
}
a = co.Counter(ids.values())
assert a == {(1, 1): 193, (1, 0): 2, (0, 1): 49, (0, 0): 2}
print("Endpoint cells", a)
g = []
for lo, hi in [(1, 1), (2, 2), (3, 3), (4, 4), (5, 6), (7, 20)]:
    selected = {k for k, r in eligible.items() if lo <= int(r["attempts"]) <= hi}
    g.append(
        (
            str(lo) if lo == hi else f"{lo}--{hi}",
            len(selected & affected),
            len(selected),
        )
    )
print("By length", g)
assert sum(i[2] for i in g) == 345 and sum(i[1] for i in g) == 75
fig = [r"""\begin{figure}[tbp]
\centering
\begin{tikzpicture}[x=1pt,y=1pt,font=\sffamily\footnotesize,inner sep=0pt,text=ink]
\node[anchor=west,font=\sffamily\small\bfseries] at (0,142) {A\quad Runs with a loss by length};
\node[anchor=west,font=\sffamily\small\bfseries] at (245,142) {B\quad Endpoints of affected tests};
\node[anchor=west] at (0,121) {Attempts};
\node[anchor=west] at (48,121) {Share of runs};
\node[anchor=east] at (217,121) {Runs};
\foreach \p in {0,20,40,60}{
\draw[black!15] (48+1.8*\p,10) -- (48+1.8*\p,110);
\node at (48+1.8*\p,0) {\p\%};}
\node at (375,120) {Final observation};
\node at (342,103) {Pass};
\node at (410,103) {No pass};
\node[anchor=east] at (304,75) {Pass};
\node[anchor=east] at (304,35) {No pass};
\node[rotate=90] at (252,55) {Initial};
"""]
for j, (label, n, m) in enumerate(g):
    y = 102 - j * 17
    fig.append(rf"""\node[anchor=east] at (30,{y}) {{{label}}};
\draw[line width=1.6pt,sea] (48,{y}) -- ({48+180*n/m:.3f},{y});
\fill[sea] ({48+180*n/m:.3f},{y}) circle (2.8pt);
\node[anchor=east] at (217,{y}) {{{n}/{m}}};""")
for i, f, bg, fg in [
    (1, 1, "ink", "white"),
    (1, 0, "rust!13", "ink"),
    (0, 1, "sea!25", "ink"),
    (0, 0, "rust!13", "ink"),
]:
    x, y = 410 - f * 68, 35 + i * 40
    fig.append(rf"""\fill[{bg}] ({x-33},{y-19}) rectangle ({x+33},{y+19});
\node[font=\sffamily\large,text={fg}] at ({x},{y}) {{{a[i,f]}}};""")
fig.append(r"""\node at (375,1) {246 distinct run--test pairs};
\end{tikzpicture}
\caption{The unit of observation changes between panels. A counts each of the 345 eligible runs once, grouped by the number of recorded attempts after baseline. B counts each affected test once per run, regardless of how often it lost a pass. A test has no pass when its report lacks a normal passing call at that endpoint. The four tests in the right column all ended with failed calls on Bake.}
\label{fig:history}
\end{figure}""")
(BASE / "history.tex").write_text("\n".join(fig) + "\n", encoding="utf-8")
