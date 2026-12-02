$env:UV_COMPILE_BYTECODE=0
$env:UV_NO_CACHE=1

if ($args.Count -eq 0) {
    exit
}
exit
uv init $args[0]
