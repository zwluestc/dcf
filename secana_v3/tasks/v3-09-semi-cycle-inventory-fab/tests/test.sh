#!/bin/sh
set -eu
python3 /tests/verifier_v3.py /work/output.xlsx /work/report_facts.json /work/report.md /tests/gt.json /logs/verifier
