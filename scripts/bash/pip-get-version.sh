#!/usr/bin/env bash

curl -s https://pypi.org/pypi/$1/json | python3 -c "import sys, json; print(json.load(sys.stdin)['info']['version'])"
