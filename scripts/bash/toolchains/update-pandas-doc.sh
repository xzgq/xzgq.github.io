#!/bin/bash

source ../common.sh

get_pandas_version() {
    local app=pandas App=Pandas APP=PANDAS site="pydata.org"
    local doc_url="https://$app.$site/docs/"
    local cache_file=$(cache_once_daily "$doc_url")
    local pkg="$app.zip"
    grep "Version</strong>:" "$cache_file" | head -1 | sed \
        -e "s/.*strong>: *//" \
        -e "s/<\/p>*$//"
}

update_pandas_doc() {
    local app=pandas App=Pandas APP=PANDAS site="pydata.org"
    local ver=$(get_pandas_version)
    local dir="$app-$ver-doc"
    local full_dir="$DOCDIR$dir"
    if [[ -f "$full_dir/index.html" ]] ; then
        printf "\33[32;1m$app document $ver already exists\33[0m\n"
        return
    fi
    local pkg="$app.zip"
    local full_pkg="$PKGDIR$app-$ver-html.zip"
    local pkg_url="https://$app.$site/docs/$pkg"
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

update_pandas_doc
exit
VER=2.3.3
[[ -z "$1" ]] || VER=$1
PKG="pandas.zip"
URL="https://pandas.pydata.org/docs/$PKG"
DIR="pandas-$VER-doc"
[[ ! -d $DIR ]] || exit
curl -OJLs $URL || exit
mkdir $DIR
unzip -d $DIR $PKG > /dev/null || exit
rm $PKG
find $DIR -type f -exec chmod 644 {} +
find $DIR -type d -exec chmod 755 {} +
grep -v "$DIR" index.html > /dev/null || exit
sed -e "s/^\( *\)\(.*-- PANDAS --.*\)$/\1\2\n\1    <li><a href=\".\/$DIR\/index.html\">Pandas $VER Documentations<\/a><\/li>/" -i index.html
