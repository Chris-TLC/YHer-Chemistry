#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

for tool in xelatex pdfinfo; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done

work=$(mktemp -d "${TMPDIR:-/tmp}/yher-brief.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
for lang in zh en; do
  for pass in 1 2; do
    xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error -file-line-error \
      -output-directory="$work" "$lang.tex" >"$work/$lang.stdout" || {
      tail -n 35 "$work/$lang.stdout" >&2
      exit 1
    }
  done
  if grep -E 'Overfull|Missing character:|undefined references' "$work/$lang.log"; then
    echo "Review $lang.tex before publishing." >&2
    exit 1
  fi
  pages=$(LC_ALL=C pdfinfo "$work/$lang.pdf" | awk '/^Pages:/{print $2}')
  [[ "$pages" == 3 ]] || { echo "Expected 3 pages in $lang, got $pages" >&2; exit 1; }
done

for lang in zh en; do
  cp "$work/$lang.pdf" "../../pages/paper/YHer-Chemistry-$lang.pdf"
done
