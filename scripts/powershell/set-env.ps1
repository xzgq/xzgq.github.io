$p = $env:USERPROFILE -replace '\\','/'
setx XDG_CONFIG_HOME $p/.config
setx XDG_DATA_HOME $p/.local/share
setx XDG_STATE_HOME $p/.local/state
setx XDG_CACHE_HOME $p/.cache
setx XDG_RUNTIME_DIR $p/tmp

