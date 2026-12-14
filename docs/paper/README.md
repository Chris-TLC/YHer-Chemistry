# YHer Chemistry · Technical notes

[中文技术说明](../pages/paper/YHer-Chemistry-zh.pdf) · [English technical note](../pages/paper/YHer-Chemistry-en.pdf) · [Anonymous pilot results](../PILOT.md)

The December notes cover the v4.1 item filters, two simulated responses to the same question, and the usability trial. Table 2 reports model weights; Table 3 reports student ratings. The linked evidence is pinned to [the pilot snapshot](https://github.com/Chris-TLC/YHer-Chemistry/tree/aba767b5e99c6cfaf2317d1ddf43fab2a3614217).

## Build the notes

[中文 LaTeX](brief/zh.tex) and [English LaTeX](brief/en.tex) share [the article layout, equations and comparison rows](brief/yher.sty). Both use 11 pt type and US Letter paper, as in the archived report.

From the repository root, with XeLaTeX, `xeCJK`, Fandol fonts and Poppler's `pdfinfo` installed:

```bash
bash docs/paper/brief/build.sh
```

The script compiles each document twice in a temporary directory. It updates the [two published PDFs](../pages/paper/) only after both pass the font, overflow and three-page checks. The archived report builds separately.

## Archive · September 2026

**File:** [`YHer_Engineering_Evidence_Report.pdf`](YHer_Engineering_Evidence_Report.pdf) (16 pages)
**Source:** [`source/`](source/) — LaTeX + BibTeX + figures, reproducible build
**Genre:** Engineering evidence report, not a peer-reviewed publication and not an arXiv preprint.

This historical report predates the pilot. Its 6,083 raw slices come from a different extraction pipeline, not the denominator for the v4.1 filters. Use the December notes for current scope, counts and trial results. See [NOTICE](../../NOTICE) for rights.

### Rebuild the archived report

Requires a LaTeX toolchain (`pdflatex` + `bibtex`):

```bash
cd source
bash compile.sh
```

The PDF in this directory is the built output of that source.
