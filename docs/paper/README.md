# YHer Chemistry · Technical notes

[中文技术说明](../pages/paper/YHer-Chemistry-zh.pdf) · [English technical note](../pages/paper/YHer-Chemistry-en.pdf) · [Anonymous pilot results](../PILOT.md)

The December notes cover the v4.1 data filters, one counterfactual run of the engine, and the usability pilot. Both use the same inputs. The figures in the second table are posterior weights, not student ratings.

The editable sources are [zh.html](brief/zh.html) and [en.html](brief/en.html), with shared [print styles](brief/print.css). From the repository root, run `node docs/paper/brief/print.cjs` with Playwright, Chromium and PingFang SC or Noto Sans CJK SC installed. Set `CHROME_BIN` for a local Chrome executable. Inspect the three A4 pages in each language after changing fonts. No network access is needed for printing.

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
