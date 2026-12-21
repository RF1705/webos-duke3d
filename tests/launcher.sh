#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/app" "$tmp/nas data"
cat > "$tmp/stub.c" <<'STUB'
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <limits.h>
extern int webos_prepare(int *, char ***);
int main(int argc, char **argv) {
    char cwd[PATH_MAX];
    if (webos_prepare(&argc, &argv)) return 1;
    if (argc != 2 || !argv[1] || argv[2] || !getcwd(cwd, sizeof(cwd))) return 2;
    printf("%s\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n", cwd, getenv("DUKE3DGRP"), argv[1],
           getenv("SDL_VIDEODRIVER"), getenv("SDL_AUDIODRIVER"), getenv("APPID"),
           getenv("XDG_RUNTIME_DIR"), getenv("SDL_WEBOS_ACCESS_POLICY_KEYS_BACK"));
    return 0;
}
STUB
gcc -D_POSIX_C_SOURCE=200809L -std=c99 -O2 -Wall -Wextra -Werror \
    "-DDATA_DIR=\"$tmp/data\"" "-DSTATE_DIR=\"$tmp/state\"" src/launcher.c "$tmp/stub.c" -o "$tmp/app/duke3d"
if "$tmp/app/duke3d"; then echo "Missing data accepted" >&2; exit 1; fi
grep -Fq 'Missing readable' "$tmp/data/launcher.log"
touch "$tmp/data/DUKE3D.GRP"
env -u SDL_VIDEODRIVER -u SDL_AUDIODRIVER -u APPID -u XDG_RUNTIME_DIR -u SDL_WEBOS_ACCESS_POLICY_KEYS_BACK "$tmp/app/duke3d" '{"@system_native_app":true}'
grep -Fxq "$tmp/data" "$tmp/data/launcher.log"
grep -Fxq DUKE3D.GRP "$tmp/data/launcher.log"
grep -Fxq -- "-j$tmp/data" "$tmp/data/launcher.log"
grep -Fxq wayland "$tmp/data/launcher.log"
grep -Fxq pulseaudio "$tmp/data/launcher.log"
grep -Fxq com.rf1705.jfduke3d "$tmp/data/launcher.log"
grep -Fxq /tmp/xdg "$tmp/data/launcher.log"
grep -Fxq true "$tmp/data/launcher.log"
APPID=custom.app XDG_RUNTIME_DIR=/custom/runtime SDL_WEBOS_ACCESS_POLICY_KEYS_BACK=false "$tmp/app/duke3d"
grep -Fxq custom.app "$tmp/data/launcher.log"
grep -Fxq /custom/runtime "$tmp/data/launcher.log"
grep -Fxq true "$tmp/data/launcher.log"
test -f "$tmp/data/user_profiles_disabled"
printf '%s\n' "$tmp/nas data" > "$tmp/data/data-directory.txt"
touch "$tmp/nas data/duke3d.grp"
"$tmp/app/duke3d"
grep -Fxq -- "-j$tmp/nas data" "$tmp/data/launcher.log"
grep -Fxq duke3d.grp "$tmp/data/launcher.log"
# Simulate a state log that cannot be opened, without changing file ownership.
rm "$tmp/data/launcher.log"
ln -s /dev/null "$tmp/data/launcher.log"
"$tmp/app/duke3d"
grep -Fxq "$tmp/state" "$tmp/state/launcher.log"
grep -Fxq -- "-j$tmp/nas data" "$tmp/state/launcher.log"
test -f "$tmp/state/user_profiles_disabled"
printf 'relative/path\n' > "$tmp/data/data-directory.txt"
if "$tmp/app/duke3d"; then exit 1; fi
echo "Native startup tests passed"
