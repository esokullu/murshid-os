#!/usr/bin/env bash
# Build a diskless Debian live image without privileged Docker or host mounts.
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
arch=${ARCH:-amd64}
case "$arch" in
    arm64) triple=aarch64-unknown-linux-gnu; qemu_packages="qemu-system-arm qemu-efi-aarch64" ;;
    amd64) triple=x86_64-unknown-linux-gnu; qemu_packages="qemu-system-x86 seabios ovmf" ;;
    *) echo "ARCH must be amd64 or arm64" >&2; exit 2 ;;
esac
webbrain=${WEBBRAIN_DIR:-"$root/../webbrain2"}
webbrain_rev=7fedf14ba72365622a21691364215ab031c5eac1
hermes_rev=d8778557d325ba4ad5c7da02ec9717c7e7b72e66
base=debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
mkdir -p .work/cache output
cache=$root/.work/cache
for tool in git curl shasum docker go uv python3 node; do command -v "$tool" >/dev/null; done
docker info >/dev/null
git -C "$webbrain" cat-file -e "$webbrain_rev:apps/webbrain-systray/go.mod"
download() {
    local path=$cache/$1
    if [ ! -f "$path" ]; then
        curl --fail --location --retry 3 --proto '=https' -o "$path.part" "$3"
        mv "$path.part" "$path"
    fi
    printf '%s  %s\n' "$2" "$path" | shasum -a 256 -c -
}
download murshid.deb 24100578d7da63c25a48f0fdd8a87b4a33227d10bae80146dcb93fbbd5ece536 \
    https://github.com/webbrain-one/webbrain/releases/download/murshid-v0.2.1/Murshid-0.2.1-linux-amd64.deb
if [ "$arch" = arm64 ]; then
    download electron-linux-arm64.zip 397c060fd9da99ab72b78787d65545b432fcadf13ef6c96658e4f525692aae0f \
        https://github.com/electron/electron/releases/download/v45.2.3/electron-v45.2.3-linux-arm64.zip
    download blood-arm64.tgz 063d8b8c98788ab6c5be7a348e6529be1c0b4be3ec47b28ce2cd40dfac1b74a9 \
        https://registry.npmjs.org/@context-dot-dev/blood-browser-linux-arm64/-/blood-browser-linux-arm64-0.1.10.tgz
    uv_archive=uv-arm64.tar.gz
    uv_digest=4bb69cf95ed13f23713bb7bc09f241896ea0c75b7c557e615a20604b82f9c403
else
    uv_archive=uv.tar.gz
    uv_digest=f68d291c75783122dad58ab77def0e13f3233f358731db5d6d7e8715603b928f
fi
download "$uv_archive" "$uv_digest" "https://github.com/astral-sh/uv/releases/download/0.13.5/uv-$triple.tar.gz"
tar -xzf "$cache/$uv_archive" -C "$cache" "uv-$triple/uv"
# Only committed files are used from WebBrain. No local settings or home directories.
companion=$(mktemp -d "$root/.work/companion.XXXXXXXX")
git -C "$webbrain" archive "$webbrain_rev:apps/webbrain-systray" | tar xf - -C "$companion"
# Reproduce the Hermes tray on a fresh clone without editing the WebBrain checkout.
git apply --directory="${companion#"$root"/}" companion/hermes-tray.patch
(cd "$companion" && CGO_ENABLED=0 GOOS=linux GOARCH="$arch" go build -trimpath -ldflags='-s -w' -o "$cache/webbrain-companion-$arch" .)
src=$cache/hermes-$hermes_rev
if [ ! -d "$src/.git" ]; then
    git clone --depth 1 --branch v1.1.2 https://github.com/NousResearch/hermes-agent.git "$src"
fi
test "$(git -C "$src" rev-parse HEAD)" = "$hermes_rev"
git -C "$src" diff --quiet HEAD
# Build the static Webapp with the release's own package manager in a separate home.
renderer=$(mktemp -d "$root/.work/renderer.XXXXXXXX")
cleanup_sources() {
    # Only these two unique scratch directories were created by this process.
    python3 -c 'import shutil, sys
for folder in sys.argv[1:]:
    shutil.rmtree(folder, ignore_errors=True)' "$companion" "$renderer"
}
trap cleanup_sources EXIT
mkdir -p "$renderer/home" "$renderer/src"
git -C "$src" archive "$hermes_rev" | tar xf - -C "$renderer/src"
(
  cd "$renderer/src"
  env -i "PATH=$PATH" "HOME=$renderer/home" "HERMES_HOME=$renderer/home/.hermes" \
    "UV_CACHE_DIR=$cache/uv-home" LANG=en_US.UTF-8 HERMES_SKIP_UPDATE_CHECK=1 \
    uv run --managed-python --python 3.14.9 --frozen --no-dev --extra web hermes webapp --build-only
)
guest=$(docker run --rm -d --platform "linux/$arch" "$base" sleep infinity)
packer=
compositor=
cleanup() {
    cleanup_sources
    if [ -n "$compositor" ]; then docker stop -t 1 "$compositor" >/dev/null || :; fi
    if [ "${KEEP_BUILD:-0}" = 1 ]; then
        printf 'Retained ARCH=%s GUEST=%s PACKER=%s\n' "$arch" "$guest" "$packer"
    else
        docker stop -t 1 "$guest" >/dev/null || :
        if [ -n "$packer" ]; then docker stop -t 1 "$packer" >/dev/null || :; fi
    fi
}
trap cleanup EXIT
# Keep the compositor toolchain out of the immutable guest.
compositor=$(docker run --rm -d --platform "linux/$arch" "$base" sleep infinity)
docker cp labwc/murshid-focus.patch "$compositor:/tmp/murshid-focus.patch"
docker exec -i "$compositor" sh <scripts/build-labwc
docker cp "$compositor:/tmp/murshid-labwc.deb" "$cache/labwc-$arch.deb"
docker cp "$cache/labwc-$arch.deb" "$guest:/tmp/murshid-labwc.deb"
docker stop -t 1 "$compositor" >/dev/null
compositor=
packer=$(docker run --rm -d "$base" sleep infinity)
{ echo "linux-image-$arch"; cat packages.list; } | docker exec -i "$guest" sh -ec 'cat >/tmp/packages.list'
docker cp "$cache/murshid.deb" "$guest:/tmp/murshid.deb"
docker cp "$cache/webbrain-companion-$arch" "$guest:/usr/local/bin/webbrain-companion"
docker exec -e DEBIAN_FRONTEND=noninteractive "$guest" sh -ec '
    apt-get update
    apt-get -o Acquire::Retries=3 install -y --no-install-recommends /tmp/murshid-labwc.deb $(cat /tmp/packages.list)'
deb=/tmp/murshid.deb
if [ "$arch" = arm64 ]; then
    docker cp "$cache/electron-linux-arm64.zip" "$guest:/tmp/electron-linux-arm64.zip"
    docker cp "$cache/blood-arm64.tgz" "$guest:/tmp/blood-arm64.tgz"
    docker exec -i "$guest" sh <scripts/murshid-arm64
    deb=/tmp/murshid-arm64.deb
fi
docker exec -e DEBIAN_FRONTEND=noninteractive "$guest" apt-get install -y --no-install-recommends "$deb"
docker cp "$cache/uv-$triple/uv" "$guest:/tmp/uv"
git -C "$src" archive "$hermes_rev" | docker exec -i "$guest" sh -ec 'mkdir -p /opt/hermes; cd /opt/hermes; tar xf -'
docker cp "$renderer/src/apps/desktop/dist-webapp" "$guest:/opt/hermes/apps/desktop/"
docker exec -w /opt/hermes -e UV_CACHE_DIR=/tmp/uv-cache -e UV_PYTHON_INSTALL_DIR=/opt/python \
    -e UV_LINK_MODE=copy -e UV_PYTHON_BIN_DIR=/tmp/bin "$guest" /tmp/uv sync \
    --managed-python --python 3.14.9 --frozen --no-dev --extra web
docker exec -i "$guest" sh <scripts/stamp-hermes
docker exec -i "$guest" sh <scripts/prepare-guest
docker exec "$guest" dpkg-query -W -f='${Package}\t${Version}\n' >"output/packages-$arch.tsv"
docker exec -e DEBIAN_FRONTEND=noninteractive -e ARCH="$arch" "$packer" sh -ec '
    if [ "$(dpkg --print-architecture)" != "$ARCH" ]; then dpkg --add-architecture "$ARCH"; fi
    apt-get update
    apt-get install -y --no-install-recommends squashfs-tools xorriso grub-common grub2-common mtools dosfstools cpio kmod xz-utils zstd
    if [ "$ARCH" = arm64 ] && [ "$(dpkg --print-architecture)" = arm64 ]; then
        apt-get install -y --no-install-recommends grub-efi-arm64-bin
    else
        cd /tmp
        set -- "grub-efi-$ARCH-bin:$ARCH"
        if [ "$ARCH" = amd64 ]; then set -- "$@" grub-pc-bin:amd64 busybox-static:amd64; fi
        apt-get download "$@"
        if [ "$ARCH" = amd64 ]; then dpkg-deb -x /tmp/busybox-static*.deb /tmp/static; fi
        for f in /tmp/grub*.deb; do dpkg-deb -x "$f" /; done
    fi'
docker cp scripts/export-root "$packer:/tmp/export-root"
docker export "$guest" | docker exec -i "$packer" /tmp/export-root
ARCH="$arch" PACKER="$packer" scripts/refresh-image
if [ "${TEST_LIVE:-0}" = 1 ]; then
    docker exec -e DEBIAN_FRONTEND=noninteractive "$packer" apt-get install -y --no-install-recommends $qemu_packages python3
    docker cp scripts/test-live.py "$packer:/tmp/test-live.py"
    docker exec "$packer" python3 /tmp/test-live.py --arch "$arch" /murshid-os.iso
fi
