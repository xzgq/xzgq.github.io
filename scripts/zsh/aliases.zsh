alias tree='tree --filesfirst'
alias tree1='tree --filesfirst --timefmt="%H:%M:%S" -sh'
alias tree2='tree --filesfirst --timefmt="%Y-%m-%d %H:%M:%S" -sh'
M8PHOST=172.19.221.131
alias ssh_m8p='ssh -p 8022 -l tom $M8PHOST'
alias sftp_m8p='sftp -P 8022 $M8PHOST'
alias dush='du -sh'
alias dushd='find . -mindepth 1 -maxdepth 1 -exec du -sh {} +'
