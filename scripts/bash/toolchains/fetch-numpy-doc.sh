#!/usr/bin/env bash

if [[ ! "$USER" = "root" ]]; then
  echo "需要root权限"
  exit
fi

cd /var/www/html || cd $PREFIX/usr/share/nginx/html
VER=2.4
[[ -z "$1" ]] || VER=$1
PKG='numpy-html.zip'
URL="https://numpy.org/doc/$VER/$PKG"
DIR="numpy-$VER-doc"
[[ ! -d "$DIR" ]] || exit
curl -OJLs "$URL" || exit
mkdir -p "$DIR"
unzip -d "$DIR" "$PKG" > /dev/null || exit
rm "$PKG"
find $DIR -type f -exec chmod 644 {} +
find $DIR -type d -exec chmod 755 {} +

grep -v "$DIR" index.html > /dev/null || exit
sed -e "s/^\( *\)\(.*-- NUMPY --.*\)$/\1\2\n\1    <li><a href=\".\/$DIR\/index.html\">Numpy $VER Documentation<\/a><\/li>/" -i index.html
