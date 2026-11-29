#!/bin/sh
set -eu
python3 /tests/verifier.py /work/output.xlsx /work/report.md /tests/gt.json /logs/verifier
