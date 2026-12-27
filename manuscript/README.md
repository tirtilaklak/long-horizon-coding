# Build the paper

[Read the PDF](../paper.pdf) · [Read the full text with tables](../paper.md) · [Cite version 2.0](https://doi.org/10.5281/zenodo.25675714)

The main file is [paper.tex](paper.tex). It includes the text, references and two TikZ figures from this directory. To compile the paper from the repository root, use [Tectonic](https://tectonic-typesetting.github.io/). We used version 0.17.0. The first build may download TeX packages.

```sh
mkdir -p rebuilt
cp manuscript/*.tex rebuilt/
(
  cd rebuilt
  tectonic --keep-intermediates paper.tex
  tectonic --keep-intermediates paper.tex
)
```

The second pass uses the first pass’s auxiliary files to settle the figure spacing. This writes `rebuilt/paper.pdf` and leaves the published copy intact. Build timestamps and TeX package versions can affect the PDF checksum.

## Recreate both figures

These commands use Python 3.11 or later with the standard library. Keep assertions enabled. The scripts read the tables in this repository and replace only the two generated TeX files. They need no trajectory downloads.

```sh
python3 manuscript/figures.py
python3 manuscript/bakefig.py
git diff --exit-code -- manuscript/history.tex manuscript/bakefigure.tex
```

[Figure 1](history.tex) groups the 345 eligible [runs](../results/runs.csv) by the number of attempts after baseline. It then counts each affected test once per run in the [event table](../results/witnesses.csv) and checks that repeated losses agree on the initial and final status. The script also checks the joint restrictions in Table 3.

[Figure 2](bakefigure.tex) follows four tests through two [Bake histories](../examples/bake/stages.csv). The panels show only agent attempts. The baseline and separate target rows stay out of both panels. [Table 4](../examples/bake/probe/observations.csv) reports the separate experiment on isolated formatting rules.

Repeat the build steps above to compile the regenerated figures. For instructions on rebuilding the analysis tables, see the [repository guide](../README.md#rebuild-from-the-original-archives).
