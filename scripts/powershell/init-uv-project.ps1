$pkgs = @(
    "pandas"
    "pyarrow"
)

foreach ($pkg in $pkgs) {
    echo uv add $pkg
}

$dev_pkgs = @(
)

foreach ($pkg in $dev_pkgs) {
    echo uv add --dev $pkg
}
