#!/bin/sh
set -eu
python3 /tests/grade.py /work/deliverables /tests/answers.json /logs/verifier/details.json
