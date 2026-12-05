#!/usr/bin/env bash

[[ "$USER" = "ecs-user" ]] || return

# 第一步
# 配置基础hostname
sudo tee /etc/hosts > /dev/null << EOF
sh0.p-inv.cn
EOF
# 设置正确的时区
sudo timedatectl set-timezone 'Asia/Shanghai'
# 备份并更新apt源配置
case $(lsb_release -cs) in
  resolute)
    SOURCES='/etc/apt/sources.list.d/ubuntu.list'
    MIRRORS='https://mirrors.cloud.aliyuncs.com/ubuntu'
    sudo cp $SOURCES $SOURCES.bak
    sudo sed "s/^\(URIs: \).*$/\1$MIRRORS/" -i $SOURCES
    ;;
esac
# 更新本地的软件包索引
sudo apt-get update -y
# 根据本地已有的软件包索引，将系统中已安装的软件包升级到最高版本
sudo apt-get upgrade -yq

# 第二步
# 安装基础工具
#   vim: 键盘驱动的文本编辑器
#   git: 分布式版本控制工具
#   git-lfs: git大文件模式
#   tree: 形成tree格式的文件目录
#   zsh: 功能强大的Shell终端
#   pass: 基于GPG的密码管理器
#   zip: ZIP压缩工具
#   unar: 综合解压工具
#   htop: 交互式系统进程监控器
#   dos2unix: DOS换行符转换工具
#   ufw: 本地防火墙
#   nginx: 本地WEB服务
#   postfix: 本地邮箱服务
#   mailutils: 本地邮箱工具
sudo apt-get install -yq \
    vim git git-lfs tree zsh pass zip unar htop dos2unix \
    ufw nginx postfix mailutils

sudo dpkg-reconfigure postfix
sudo sed 's/\(mailbox_size_limit = \).*/message_size_limit = 512000\n\151200000/' -i /etc/postfix/main.cf
sudo chown root:root /var/spool/postfix/etc/resolv.conf

# 第三步
# 配置基础crontab
gen_cron() {
  local CRONDIR="/etc/cron.$1"
  sudo mkdir -p $CRONDIR
  local CRONFILE="$CRONDIR/$2"
  sudo tee "$CRONFILE" > /dev/null
  sudo chmod 755 "$CRONFILE"
}

#   0300：配置每天03:00要执行的内容
gen_cron 0300 github-mirror << EOF
#!/usr/bin/env bash

[[ "\$USER" = "git" ]] || exit
~/github/mirror.sh
EOF
#   0500：配置每天05:00要执行的内容
gen_cron 0500 apt-refresh << EOF
#!/usr/bin/env bash

[[ "\$USER" = "root" ]] || exit

resolvectl flush-caches
apt-get update -y
apt-get upgrade -yq
EOF
sudo chmod 755 $CRONFILE
sudo tee -a /etc/crontab > /dev/null << EOF
0  5    * * *   root	test -x /usr/sbin/anacron || ( cd / && run-parts --report $CRONDIR )
EOF

# 第四步
# 配置sshd_config
sudo sed -i /etc/ssh/sshd_config \
  -e 's/#\(Port 22\)/\1\nPort 9922/' \
  -e 's/#\(PermitRootLogin \)yes/\1 no/' \
  -e 's/#\(ClientAliveInterval \).*/\130/'

sudo systemctl daemon-reload
sudo systemctl restart ssh.socket

config_ohmyzsh() {
local THEUSER=$1
local HOMEDIR="/home/$THEUSER"
sudo -u $THEUSER tee "$HOMEDIR/install-ohmyzsh.sh" > /dev/null << EOF
#!/usr/bin/env sh

cd ~
REMOTE='https://mirrors.tuna.tsinghua.edu.cn/git/ohmyzsh.git'
git clone \$MIRROR
pushd ohmyzsh/tools > /dev/null
echo 安装过程会启动zsh，exit或Ctrl+D退出
ZSH="\$XDG_DATA_HOME/oh-my-zsh"
ZDOTDIR="\$XDG_CONFIG_HOME/zsh"
REMOTE=\$REMOTE ZSH=\$ZSH ZDOTDIR=\$ZDOTDIR sh install.sh --unattended
popd > /dev/null
rm -rf ohmyzsh
# 配置oh-my-zsh的风格主题
sed -i -e 's/\(ZSH_THEME=\).*/\1"darkblood"/' $ZDOTDIR/.zshrc
# 配置oh-my-zsh自动更新
sed -i -e "s/# \(zstyle ':omz:update' mode auto .*\)/\1/" $ZDOTDIR/.zshrc
EOF
sudo -u $THEUSER sh "$HOMEDIR/install-ohmyzsh.sh"
}

# 第五步
# 基础用户配置
config() {
local THEUSER=ecs-user
local HOMEDIR="/home/$THEUSER"
# 配置git
mkdir -p $HOMEDIR/.config/git
touch $HOMEDIR/.config/git/config
git config --global 'url.git@localhost:github/.insteadOf' 'https://github.com/'
git config --global 'url.git@localhost:github/.insteadOf' 'git@github.com:'
git config --global 'url.git@localhost:github/.insteadOf' 'git@github:'
git config --global 'url.git@localhost:github/.insteadOf' 'github:'
git config --global 'core.quotepath' 'false'
git config --global 'init.defaultbranch' 'master'
git config --global 'i18n.logoutputencoding' 'utf-8'
git config --global 'i18n.commit.encoding' 'utf-8'
git config --global 'pull.rebase' 'false'
cat > $HOMEDIR/.config/git/github-config << EOF
[user]
	name = xzgq
	email = 17732086+xzgq@users.noreply.github.com 
EOF
cat > $HOMEDIR/.config/git/gitee-config << EOF
[user]
	name = XZGQ
	email = 681984+xzgq@user.noreply.gitee.com
EOF
git config --global 'includeIf.hasconfig:remote.*.url:git@github.com:**.path' '~/.github-config'
git config --global 'includeIf.hasconfig:remote.*.url:https://github.com/**.path' '~/.github-config'
git config --global 'includeIf.hasconfig:remote.*.url:xzgq@gitee.com:**.path' '~/.gitee-config'
git config --global 'includeIf.hasconfig:remote.*.url:https://gitee.com/**.path' '~/.gitee-config'
touch $HOMEDIR/.config/git/ignore
# 配置ssh_config
local SSHDIR="$HOMEDIR/.ssh"
local KEYFILE="$SSHDIR/id_ed25519"
ssh-keygen -q -N "" -C "$THEUSER@sh0.p-inv.cn" -t ed25519 -f $KEYFILE
cat $KEYFILE.pub
cat > "$SSHDIR/config" << EOF
Host gitee
    HostName gitee.com
    User XZGQ
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

Host github
    HostName github.com
    User git
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

Host sh1
    HostName sh1.p-inv.cn
    User $THEUSER
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

EOF

config_ohmyzsh $THEUSER
}

config


# 第六步
# 配置ufw防火墙
sudo systemctl enable ufw
sudo ufw allow ssh
sudo ufw allow 9922/tcp
sudo ufw allow 1666/tcp
sudo ufw enable
sudo systemctl restart sshd
sudo systemctl restart ufw

# 第七步
# 配置磁盘交换文件
sudo swapoff -a
SWAPFILE=/var/swapfile
sudo dd if=/dev/zero of=$SWAPFILE bs=1G count=6
sudo chmod 600 $SWAPFILE
sudo mkswap $SWAPFILE
sudo tee /etc/sysctl.d/99-swappiness.conf > /dev/null << EOF
vm.swappiness = 70
EOF
sudo swapon -a
free -m

# 第八步
# 配置基础用户
config_user() {
local THEUSER=$1
local HOMEDIR="/home/$THEUSER"
local SSHDIR="$HOMEDIR/.ssh"
local KEYFILE="$SSHDIR/id_ed25519"
sudo -u $THEUSER ssh-keygen -q -N "" -C "$THEUSER@sh0.p-inv.cn" -t ed25519 -f $KEYFILE
sudo -u $THEUSER cat $KEYFILE.pub
sudo -u $THEUSER tee "$SSHDIR/config" > /dev/null << EOF
Host gitee
    HostName gitee.com
    User XZGQ
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

Host github
    HostName github.com
    User git
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

Host sh1
    HostName sh1.p-inv.cn
    User $THEUSER
    PrefererdAuthentications publickey
    IdentifyFile ~/.ssh/id_ed25519

EOF

sudo -u $THEUSER tee > $HOMEDIR/install-ohmyzsh.sh << EOF
#!/usr/bin/env  sh

cd ~
REMOTE='https://mirrors.tuna.tsinghua.edu.cn/git/ohmyzsh.git'
git clone \$REMOTE
pushd ohmyzsh/tools > /dev/null
REMOTE=\$REMOTE sh install.sh
popd > /dev/null
rm -rf ohmyzsh
sed -i -e "s/\(ZSH_THEME=\).*/\1\"darkblood\"/" ~/.zshrc
sed -i -e "s/# \(zstyle ':omz:update' mode auto .*\)/\1/" ~/.zshrc
EOF
sudo -u $THEUSER sh $HOMEDIR/install-ohmyzsh.sh
sudo -u $THEUSER rm $HOMEDIR/install-ohmyzsh.sh
sudo -u $THEUSER tee -a "$HOMEDIR/.zshenv" > /dev/null << EOF
export XDG_CONFIG_HOME="\${XDG_CONFIG_HOME:-\$HOME/.config}"
export XDG_DATA_HOME="\${XDG_DATA_HOME:-\$HOME/.local/share}"
export XDG_STATE_HOME="\${XDG_STATE_HOME:-\$HOME/.local/state}"
export XDG_CACHE_HOME="\${XDG_CACHE_HOME:-\$HOME/.cache}"
export XDG_RUNTIME_DIR="\${XDG_RUNTIME_DIR:-/run/user/\$UID}"
export ZDOTDIR="\$XDG_CONFIG_HOME/zsh"
EOF
for file in .zshrc .zprofile .zlogin .zlogout .zsh_history; do
  sudo -u $THEUSER mv "$HOMEDIR/$file" "$HOMEDIR/.config/zsh/$file"
done
sudo -u $THEUSER tee -u "$HOMEDIR/.config/zsh/.zshrc" > /dev/null << EOF
export HISTFILE="\${XDG_DATA_HOME:-\$HOME/.local/share}/zsh/.zsh_history"
zstyle ':completion:*' cache-path "\${XDG_CACHE_HOME:-\$HOME/.cache}/zsh/zcompcache"
compinit -d "${XDG_CACHE_HOME:-$HOME/.cache}/zsh/zcompdump-$ZSH_VERSION"
EOF
local ZSHDIR="$HOMEDIR/.oh-my-zsh"
sudo -u $THEUSER tee -a "$ZSHDIR/custom/aliases.zsh" > /dev/null << EOF
alias dush='du -sh'
alias dushd='find . -mindepth 1 -maxdepth 1 -type d -exec du -sh {}+'
alias tree0='tree --dirsfirst --gitignore'
alias tree1='tree --dirsfirst --gitignore --timefmt="%Y-%m-%d %H:%M:%S" -sh'
alias vi='/usr/bin/vim -i ~/.cache/vim/viminfo'
alias vim='/usr/bin/vim -i ~/.cache/vim/viminfo'
EOF
}

sudo useradd -m -s /usr/bin/zsh -G users tom
config_user tom
gen_user git
