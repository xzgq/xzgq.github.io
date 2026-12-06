#!/bin/bash

source ../common.sh

get_python_version() {
    local app=python App=Python APP=PYTHON site="python.org"
    local doc_url="https://www.$site/doc/versions/"
    local URL1="https://docs.$site/release/"
    echo cache_once_daily "$doc_url"
    local cache_file=$(cache_once_daily "$doc_url")
    grep "$URL1" "$cache_file" | head -1 | sed \
        -e "s/.*https:\/\/docs\.$site\/release\///" \
        -e "s/\/.*$//"
}

update_python_doc() {
    local app=python App=Python APP=PYTHON site="python.org"
    local ver=$(get_python_version)
    local dir="$app-$ver-doc"
    local full_dir="$DOCDIR$dir"
    if [ -f "$full_dir/index.html" ] ; then
        printf "\33[32;1m$App document $ver already exists\33[0m\n"
        return
    fi
    local sdir="python-$ver-docs-html"
    local pkg="$sdir.zip"
    local full_pkg="$PKGDIR$app-$ver-html.zip"
    local pkg_url="https://www.$site/ftp/python/doc/$ver/$pkg"
    if [ -f "$full_pkg" ] ; then
        printf "\33[32;1m$App document $ver package already exists\33[0m\n"
    elif wget -q -O "$full_pkg" "$pkg_url" > /dev/null ; then
        printf "\33[32;1m$App document $ver package download succeed\33[0m\n"
    else
        printf "\33[32;1m$App document $ver package download failed\33[0m\n"
        return
    fi
    mkdir -p "$full_dir"
    if [ -f "$full_dir/index.html" ] ; then
        printf "\33[32;1m$App document $ver already ready\33[0m\n"
        return
    else
        if unzip -d "$full_dir" "$full_pkg" > /dev/null ; then
            mv "$full_dir/$sdir"/* "$full_dir"
            rm -rf "$full_dir/$sdir"
            printf "\33[32;1m$App document $ver extract succeed\33[0m\n"
        else
            printf "\33[31;1m$App document $ver extract failed\33[0m\n"
            return
        fi
    fi
    find $full_dir -type f -exec chmod 644 {} +
    find $full_dir -type d -exec chmod 755 {} +
    [ -f "$HOMEPAGE" ] || return
    sed -e "s/^\( *\)\(.*-- $APP --.*\)$/\1\2\n\1    <li><a href=\".\/doc\/$dir\/index.html\">$App $ver Documentation<\/a><\/li>/" -i $HOMEPAGE
}

get_python_version
exit
update_python_doc
exit
VER=3.13.11
[[ -z "$1" ]] || VER=$1
SDIR="python-$VER-docs-html"
PKG="$SDIR.zip"
# https://www.python.org/ftp/python/doc/3.13.10/python-3.13.10-docs-html.zip
URL="https://www.python.org/ftp/python/doc/$VER/$PKG"
DIR="python-$VER-doc"
[[ ! -d $DIR ]] || exit
curl -OJLs $URL || exit
mkdir $DIR
unzip -d $DIR $PKG > /dev/null || exit
rm $PKG
mv $DIR/$SDIR/* $DIR/
rm -r $DIR/$SDIR
find $DIR -type f -exec chmod 644 {} +
find $DIR -type d -exec chmod 755 {} +
grep -v "$DIR" index.html > /dev/null || exit
sed -e "s/^\( *\)\(.*-- PYTHON --.*\)$/\1\2\n\1    <li><a href=\".\/$DIR\/index.html\">Python $VER Documentation<\/a><\/li>/" -i index.html
