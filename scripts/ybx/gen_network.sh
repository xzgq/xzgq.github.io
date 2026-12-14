#!/bin/bash

gen_interfaces() {
  ip -o addr show | awk '$2 != "lo" {print $2}' | sort -u
}

is_interface_on() {
  ip link show $1 | grep UP > /dev/null
}

gen_inets() {
  ip -o addr show dev $1 -temporary scope global | awk '{print $3}'
}

gen_ips() {
  ip -o -4 addr show dev $1 scope global | awk '{print $4}'
  ip -o -6 addr show dev $1 -temporary scope global | awk '{print $4}'
}

gen_gateway() {
  case $1 in
    inet) ip -o -4 route show default dev $2 | awk '{print $3}' ;;
    inet6) ip -o -6 route show default dev $2 | grep -v 'fe80::' | awk '{print $3}' ;;
  esac
}

gen_nameservers0() {
  resolvectl dns $1 | awk '{print $4, $5}' | while IFS= read -r line ; do
    printf "          - %s\n" $line
  done
}

gen_nameservers1() {
  domain4=$(resolvectl dns $1 | awk '{print $4, $5}' | tr ' ' '\n' | grep '.')
  domain6=$(resolvectl dns $1 | awk '{print $4, $5}' | tr ' ' '\n' | grep ':')
  echo inet $domain4
  echo inet6 $domain6
}

gen_addresses() {
  ip -o addr show dev $1 -temporary scope global | awk '{print $4}' | while IFS= read -r line ; do
    printf "        - %s\n" $line
  done
}

cat << EOF
# Let NetworkManager manage all devices on this system
network:
  version: 2
  renderer: NetworkManager
  ethernets:
EOF

gen_routes() {
  [ -z "$1" ] && return
  interface=$1
  is_interface_on $interface || return
  echo $?
  printf "    %s:\n" $interface
  printf "      nameservers:\n"
  printf "        addresses:\n"
  gen_nameservers0 $interface
  printf "      addresses:\n"
  gen_addresses $interface
  printf "      routes:\n"

  gateway4=$(gen_gateway inet $interface)
  gateway6=$(gen_gateway inet6 $interface)

  printf "        - to: default\n"
  printf "          via: %s\n" $gateway4
  printf "          table: 100\n"

  if [ -n "$gateway6" ] ; then
    printf "        - to: default\n"
    printf "          via: %s\n" $gateway6
    printf "          table: 100\n"
  fi

  gen_nameservers1 $interface | while read -a line ; do
    inet=${line[0]}
    domain=${line[1]}
    printf "        - to: %s\n" "$domain"
    printf "          via: %s\n" $(gen_gateway $inet $interface)
    printf "          table: 100\n"
  done

  while IFS= read -r line ; do
    if [ "${line:0:8}" = "# TABLE=" ] ; then
      table=${line:8}
      metric=
      continue
    elif [ "${line:0:9}" = "# METRIC=" ] ; then
      metric=${line:9}
      table=
      continue
    elif [ "${line:0:1}" = "#" ] ; then
      continue
    fi
    printf "        - to: %s\n" "$line"
    printf "          via: %s\n" $4
    [ -z "$table" ] || printf "          table: %s\n" $table
    [ -z "$metric" ] || printf "          metric: %s\n" $metric
  done
}

gen_routes wlp2s0 << EOF
# TABLE=100
172.172.172.40/32 # dns-server
172.16.202.248/32 # dns-server
EOF
exit
gen_routes0() {
cat << EOF
    $1:
      dhcp4: false
      nameservers:
        addresses: [$2]
      addresses: [$3]
      routes:
        - to: 0.0.0.0/0
          via: $4
          metric: 600
EOF


gen_routes0 \
  "enx00e04f825c41" \
  "172.172.172.40, 172.16.202.248" \
  "172.16.25.59/24, fe80::3a51:c62f:8ef5:b235/64" \
  "172.16.25.254" \
  << EOF
172.16.188.0/24 # abc
# 公司应用框架基础开发平台
172.16.204.59/24
# 172.168.199.3  # et/wps/wpp/公司合同管理系统
# 172.168.199.6 # 公司数字档案管理系统
# 172.168.199.9  # 公司人力资源系统/费控系统
# 172.168.199.20 # 公司内网首页
# 172.168.199.22 # 公司OA
# 172.168.199.25 # 公司资产管理系统
# 172.168.199.27 # et/wps/wps/wpsdoccenter/wpsoffice/公司客户关系管理系统
172.16.199.0/24
# 1.92.83.204    # wps
1.92.83.0/24
172.16.200.0/24 # abc
172.16.204.0/24 # abc
172.16.209.0/24 # abc
172.16.252.0/24 # abc
172.16.25.0/24 # abc
# baidu.com
110.242.70.57
110.242.69.21
EOF

gen_routes1() {
cat << EOF
    $1:
      addresses:
        - $2
        - $3
      routes:
        - to: default
          via: $4
          metric: 800
        - to: default
          via: $6
          metric: 800
EOF

while IFS= read -r line ; do
  [ "${line:0:1}" = "# IPV6" ] && break
  [ "${line:0:1}" = "#" ] && continue
  printf "        - to: %s\n" "$line"
  printf "          via: %s\n" $4
  printf "          metric: 100\n"
done

while IFS= read -r line ; do
  [ "${line:0:1}" = "#" ] && continue
  printf "        - to: %s\n" "$line"
  printf "          via: %s\n" $6
  printf "          metric: 100\n"
done

}


gen_routes1 \
  "wlp2s0" \
  "172.19.254.198:172.19.254.176" \
  "" \
  "fe80::3c1b:d5ff:feb2:437b" \
  << EOF
# github.com
20.205.243.166
140.82.112.3
10.165.203.154
EOF
