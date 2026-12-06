#!/usr/bin/env bash

CORES=4
VER=3.14.10
[ -z "$1" ] || VER=$1
VV=${VER%.*}
DIR="Python-$VER"
PKG="${DIR}.tar.xz"
SRCDIR="$DIR"
BLDDIR="${DIR}-build"
mkdir -p $BLDDIR
cd $BLDDIR
PREFIX=$HOME/.local
LIBDIR=$PREFIX/lib
#  --enable-optimizations \
OPTIONS="\
  --enable-shared \
  --prefix=$PREFIX/$VV \
"
export LD_LIBRARY_PATH=$LIBDIR
CC=/usr/bin/gcc \
CXX=/usr/bin/g++ \
CFLAGS="-I$PREFIX/include" \
CXXFLAGS="-I$PREFIX/include" \
LDFLAGS="-L$LIBDIR" \
../$SRCDIR/configure $OPTIONS || exit
make -j $CORES || exit
make install

