#!/usr/bin/env bash

set -u

while read -r pkg; do
  [[ -z "$pkg" || "${pkg:0:1}" = "#" ]] && continue
  while true; do
    if [[ -n "${ZSH_VERSION:-}" ]]; then
      read -k 1 "ans?  安装 $pkg ? [Y/n/q] " < /dev/tty; echo
    elif [[ -n "${BASH_VERSION:-}" ]]; then
      read -n 1 -p "  安装 $pkg ? [Y/n/q] " ans < /dev/tty; echo
    fi
    case "${ans:-y}" in
      [Yy]) uv add "$pkg"; break ;;
      [Nn]) echo "  跳过 $pkg"; break ;;
      [Qq]) echo "退出"; exit 0 ;;
      *)    echo "  请输入 y/n/q" ;;
    esac
  done
done << EOF
pandas
pyarrow
polars
EOF
