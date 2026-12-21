#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/app" "$tmp/nas data"
gcc -std=c99 -O2 -Wall -Wextra -Werror "-DDATA_DIR=\"$tmp/data\"" src/launcher.c -o "$tmp/app/launcher"
cat > "$tmp/app/duke3d" <<'STUB'
#!/bin/sh
printf '%s\n' "$PWD" "$DUKE3DGRP" "$1" "$SDL_VIDEODRIVER" "$SDL_AUDIODRIVER" "$APPID" "$XDG_RUNTIME_DIR" "$SDL_WEBOS_ACCESS_POLICY_KEYS_BACK"
STUB
chmod +x "$tmp/app/duke3d"
if "$tmp/app/launcher"; then
    echo "Missing data accepted" >&2
    exit 1
fi
grep -Fq 'Missing readable' "$tmp/data/launcher.log"
touch "$tmp/data/DUKE3D.GRP"
env -u SDL_VIDEODRIVER -u SDL_AUDIODRIVER -u APPID -u XDG_RUNTIME_DIR -u SDL_WEBOS_ACCESS_POLICY_KEYS_BACK "$tmp/app/launcher"
grep -Fxq "$tmp/data" "$tmp/data/launcher.log"
grep -Fxq DUKE3D.GRP "$tmp/data/launcher.log"
grep -Fxq -- "-j$tmp/data" "$tmp/data/launcher.log"
grep -Fxq wayland "$tmp/data/launcher.log"
grep -Fxq pulseaudio "$tmp/data/launcher.log"
grep -Fxq com.rf1705.jfduke3d "$tmp/data/launcher.log"
grep -Fxq /tmp/xdg "$tmp/data/launcher.log"
grep -Fxq true "$tmp/data/launcher.log"
APPID=custom.app XDG_RUNTIME_DIR=/custom/runtime SDL_WEBOS_ACCESS_POLICY_KEYS_BACK=false "$tmp/app/launcher"
grep -Fxq custom.app "$tmp/data/launcher.log"
grep -Fxq /custom/runtime "$tmp/data/launcher.log"
grep -Fxq true "$tmp/data/launcher.log"
APPID= XDG_RUNTIME_DIR= "$tmp/app/launcher"
grep -Fxq com.rf1705.jfduke3d "$tmp/data/launcher.log"
grep -Fxq /tmp/xdg "$tmp/data/launcher.log"
test -f "$tmp/data/user_profiles_disabled"
printf '%s\n' "$tmp/nas data" > "$tmp/data/data-directory.txt"
touch "$tmp/nas data/duke3d.grp"
"$tmp/app/launcher"
grep -Fxq -- "-j$tmp/nas data" "$tmp/data/launcher.log"
grep -Fxq duke3d.grp "$tmp/data/launcher.log"
printf 'relative/path\n' > "$tmp/data/data-directory.txt"
if "$tmp/app/launcher"; then exit 1; fi
echo "Launcher tests passed"
