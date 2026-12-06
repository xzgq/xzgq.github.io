#!/usr/bin/env bash

for ((i=1;i<=300;i++)); do
    idx=000$i
    idx=${idx: -4}
    [[ -f zero$idx ]] && continue
    dd if=/dev/zero of=zero$idx bs=100M count=10
    df -h | grep '/dev/nvme'
done
