setx UV_COMPILE_BYTECODE 0
setx UV_NO_CACHE 1

uv python install --upgrade
uv tool install --upgrade ruff
uv tool install --upgrade 'pyright[nodejs]'
uv tool install --upgrade bandit
uv tool install --upgrade safety
uv tool install --upgrade 'scancode-toolkit[full]'
