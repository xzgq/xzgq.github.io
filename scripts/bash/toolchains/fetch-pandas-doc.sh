#!/bin/bash

VER=3.15.2
[ -z "$1" ] || VER=$1
wget https://www.python.org/ftp/python/doc/$VER/python-$VER-docs-html.zip

