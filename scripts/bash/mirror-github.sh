#!/usr/bin/env bash

cd ~/github

BASE_URL="https://xzgq.github.io/config/mirror/github.list"
if ! wget -qN -O .mirror.list $BASE_URL; then
  echo "下载失败"
  exit
fi
while read project ; do
  [[ -z "${project// /}" || "${project:0:1}" = "#" ]] && continue
  if ! [[ -z "$1" ]] ; then
    ( echo "$project" | grep "$1" > /dev/null ) || continue
  fi
  url="https://github.com/$project.git"
  xurl="git@github.com:$project.git"
  if [[ -d $project.git ]] ; then
    (
      pushd $project.git > /dev/null || return
      git fetch > /dev/null
      popd > /dev/null || return
    ) # &
  else
    (
      # git clone --mirror $url $project.git || 
      git clone --mirror $xurl $project.git > /dev/null
    ) # &
  fi
done < .mirror.list
