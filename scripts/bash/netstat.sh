#!/bin/bash

cache_file="$HOME/.cache/netstat/netstat.tmp"
if [ "$1" = "-f" ] ; then
    rm $cache_file
    shift
fi
[ -f "$cache_file" ] || netstat -t > $cache_file
cat $cache_file | while read -a line ; do
    echo ${line[4]}
done | ( [ -z "$1" ] && grep -E "." || grep -E "$1" )
