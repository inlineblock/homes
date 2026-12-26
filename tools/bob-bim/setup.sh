#!/usr/bin/env bash
# Install a private copy of Bob and the Python IFC tools in this checkout.
set -euo pipefail
CDPATH= cd "$(dirname "$0")"

# Bndrwe/bob v1.3.1, pinned from the release's SHA256SUMS.
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64)
        asset=bob-linux-x86_64
        sha=194acbf78ad2765b30da6ff67eefb4c1f3aa0c3e109a03acf673591685595896
        for flag in avx2 fma bmi1 bmi2; do
            if ! grep -qw "$flag" /proc/cpuinfo; then
                asset=bob-linux-x86_64-noavx
                sha=3f7acbce0df84256ce31658d1e19edfff34877b16ef3862913ce8099ec1e74e8
                break
            fi
        done
        ;;
    Darwin-arm64)
        asset=bob-macos-arm64
        sha=f054ea4d2e56578a40b0bf4747e82b73b8aa465f97d69c9d79936ca6441e358e
        ;;
    Darwin-x86_64)
        asset=bob-macos-x86_64
        sha=998a35286b35b6ac47dc91fd1ebf90127e741326becb02471c194ba1fbd44082
        ;;
    *)
        echo "Bob BIM requires x86-64 Linux (including WSL) or macOS on Intel or Apple Silicon." >&2
        exit 1
        ;;
esac

if [[ ! -x .venv/bin/python ]]; then
    python="${PYTHON:-python3}"
    "$python" -c 'import sys
if not (3, 11) <= sys.version_info < (3, 15):
    sys.exit("Use Python 3.11–3.14. For example, set PYTHON=python3.12 and rerun setup.")'
    "$python" -m venv .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
.venv/bin/python -m pip check

check_bob() {
    .venv/bin/python - "$1" "$sha" <<'PY'
import hashlib
import sys
with open(sys.argv[1], "rb") as f:
    sys.exit(hashlib.file_digest(f, "sha256").hexdigest() != sys.argv[2])
PY
}

mkdir -p bin
if [[ ! -f bin/bob ]] || ! check_bob bin/bob; then
    download=$(mktemp bin/bob.XXXXXXXX)
    trap 'rm -f "$download"' EXIT
    curl --fail --location --silent --show-error --retry 2 \
        "https://github.com/Bndrwe/bob/releases/download/v1.3.1/$asset" -o "$download"
    check_bob "$download" || { echo "Bob checksum mismatch for $asset" >&2; exit 1; }
    chmod 755 "$download"
    mv "$download" bin/bob
    trap - EXIT
fi

commands/bob version
commands/bob bim --help >/dev/null
commands/bob eval --scene --json examples/pavilion.pipe | .venv/bin/python -c '
import json, sys
r = json.load(sys.stdin)
if not r.get("ok") or len(r["parts"]) != 18 or not all(p["watertight"] for p in r["parts"].values()):
    sys.exit("Pavilion geometry check failed")
print("Bob evaluated all 18 closed pavilion parts.")
'
