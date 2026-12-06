#!/usr/bin/env bash

curl -s https://pypi.org/pypi/numpy/json | python3 -c "import sys, json; print(json.load(sys.stdin)['info']['version'])"
