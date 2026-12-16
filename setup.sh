#!/usr/bin/env bash
set -euo pipefail

if [[ $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then
    printf 'This installer requires Linux x86_64.\n' >&2
    exit 1
fi

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
tools="$root/.tools"
uv_version=0.11.17
uv="$tools/uv/$uv_version/uv"

mkdir -p -- "$(dirname -- "$uv")"
if [[ ! -x $uv ]]; then
    archive=uv-x86_64-unknown-linux-gnu.tar.gz
    url="https://github.com/astral-sh/uv/releases/download/$uv_version/$archive"
    sha256=0017ccecaeb4d431d7f93b583ebff0c5c38e00eb734fcf13d05f72ca419125fe
    staging=$(mktemp -d -- "$tools/.uv-XXXXXXXX")
    trap 'rm -rf -- "$staging"' EXIT

    printf 'Downloading uv %s...\n' "$uv_version"
    curl --fail --silent --show-error --location --retry 2 --output "$staging/$archive" "$url"
    printf '%s  %s\n' "$sha256" "$staging/$archive" | sha256sum --check --quiet
    tar -xzf "$staging/$archive" -C "$staging" "${archive%.tar.gz}/uv"
    mv -f -- "$staging/${archive%.tar.gz}/uv" "$uv"
fi

export UV_CACHE_DIR="$tools/uv-cache"
export UV_PYTHON_INSTALL_DIR="$tools/python"
export UV_PROJECT_ENVIRONMENT="$root/.venv"

"$uv" sync --project "$root" --locked --managed-python
"$UV_PROJECT_ENVIRONMENT/bin/python" -I "$root/scripts/video.py" setup
