#!/usr/bin/env bash

P4VER=26.2
BASEURL=https://cdist2.perforce.com/perforce/r$P4VER
sudo useradd -m -s /usr/bin/bash perforce
sudo mkdir -p /opt/perforce/p4root
sudo chown -R perforce:perforce /opt/perforce/p4root
sudo wget -qN -O /usr/local/bin/p4d $BASEURL/bin.linux26x86_64/p4d
sudo wget -qN -O /usr/local/bin/p4 $BASEURL/bin.linux26x86_64/p4
sudo chmod +x /usr/local/bin/p4d /usr/local/bin/p4
sudo tee /etc/systemd/system/p4d.service > /dev/null << EOF
[Unit]
Description=Perforce Helix Core Server
After=network.target

[Service]
Type=forking
User=perforce
Group=perforce
Environment=P4ROOT=/opt/perforce/p4root
Environment=P4PORT=1666
ExecStart=/usr/local/bin/p4d -r \$P4ROOT -p \$P4PORT -d
ExecStop=/usr/local/bin/p4d -r \$P4ROOT -p \$P4PORT -x
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
sudo 
sudo systemctl daemon-reload || exit
sudo systemctl enable --now p4d
sudo systemctl status p4d
sudo -u perforce p4 password
sudo -u perforce p4 user -f XZGQ
sudo -u perforce p4 XZGQ
