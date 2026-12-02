#!/usr/bin/env bash

curl -LsSf https://astral.sh/uv/install.sh | sh

uv python install --upgrade
uv tool install --upgrade ruff
uv tool install --upgrade 'pyright[nodejs]'
uv tool install --upgrade bandit
uv tool install --upgrade safety
uv tool install --upgrade 'scancode-toolkit[full]'


