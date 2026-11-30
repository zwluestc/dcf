#!/bin/sh
set -eu
for file in /solution/phase[123]_*.xlsx; do
  phase=${file#/solution/phase}; phase=${phase%%_*}
  cp "/solution/phase${phase}_ic_memo.md" /work/ic_memo.md
  cp "$file" /work/model.xlsx
  dcf_gate submit "$phase" /work/model.xlsx
done
