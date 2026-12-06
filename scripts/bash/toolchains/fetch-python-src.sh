#!/usr/bin/env bash

VER=3.14.10
[ -z "$1" ] || VER=$1
wget https://www.python.org/ftp/python/$VER/Python-$VER.tar.xz
