#!/usr/bin/env bash


BASE_URL="https://xzgq.github.io/config/mirror/github.list"
if ! wget -qN -O .mirror.list $BASE_URL; then
  echo "下载失败"
  exit
fi
while read project; do
  [[ -z "${project// /}" || "${project:0:1}" = "#" ]] && continue
  if ! [[ -z "$1" ]] ; then
    ( echo "$project" | grep "$1" > /dev/null ) || continue
  fi
  [[ -d "$project.git" ]] || continue
  url="https://github.com/$project.git"
  xurl="git@github.com:$project.git"
  pushd "$project.git" > /dev/null
  if git remote -v | grep 'https://github.com' > /dev/null; then
    echo "$project.git"
  fi
  popd > /dev/null
done < .mirror.list
