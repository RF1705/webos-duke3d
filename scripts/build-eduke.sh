#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
work="$root/work"
dist="$root/dist-eduke"
sdk="$work/arm-webos-linux-gnueabi_sdk-buildroot"
export WEBOS_SDL="$work/sdl"
upstream="$work/eduke32"
stage="$work/package-eduke"
source_rev=6dd80dad2372564d40ed8cf7a3731be927634823
gl4es_rev=afa2a3466a91b6e84c284e95e7586107c4cbd869
sdk_tag=webos-a38c582
sdl_tag=release-2.30.12-webos.5
sdl_archive=SDL2-2.30.12-webos.tar.gz
mkdir -p "$work" "$dist"
if [[ ! -x "$sdk/bin/arm-webos-linux-gnueabi-gcc" ]]; then
    curl -fsSL --retry 3 "https://github.com/openlgtv/buildroot-nc4/releases/download/$sdk_tag/arm-webos-linux-gnueabi_sdk-buildroot-x86_64.tar.gz" -o "$work/sdk.tar.gz"
    tar -xzf "$work/sdk.tar.gz" -C "$work"
    "$sdk/relocate-sdk.sh"
fi
if [[ ! -e "$WEBOS_SDL/lib/libSDL2-2.0.so.0" ]]; then
    mkdir -p "$work/sdl-extracted" "$WEBOS_SDL"
    curl -fsSL --retry 3 "https://github.com/webosbrew/SDL-webOS/releases/download/$sdl_tag/$sdl_archive" -o "$work/sdl.tar.gz"
    tar -xzf "$work/sdl.tar.gz" -C "$work/sdl-extracted"
    header=$(find "$work/sdl-extracted" -type d -path '*/include/SDL2' -print -quit)
    test -n "$header"
    cp -a "${header%/include/SDL2}/." "$WEBOS_SDL/"
fi
test -e "$WEBOS_SDL/lib/libSDL2-2.0.so.0"
gl4es="$work/gl4es"
for pair in "emileb/eduke32_mobile:$upstream:$source_rev" "ptitSeb/gl4es:$gl4es:$gl4es_rev"; do
    IFS=: read -r repo path rev <<< "$pair"
    if [[ ! -d "$path/.git" ]]; then git clone --no-checkout "https://github.com/$repo.git" "$path"; fi
    git -C "$path" checkout --force --detach "$rev"
    git -C "$path" submodule update --init --recursive
done
python3 "$root/scripts/patch-eduke.py" "$upstream"
python3 "$root/scripts/patch-gl4es.py" "$gl4es"
cross="$sdk/bin/arm-webos-linux-gnueabi-"
sysroot=$("$(printf '%sgcc' "$cross")" -print-sysroot)
cmake -S "$gl4es" -B "$work/gl4es-build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=arm \
    -DCMAKE_C_COMPILER="$cross"gcc -DCMAKE_CXX_COMPILER="$cross"g++ \
    -DCMAKE_SYSROOT="$sysroot" -DNOX11=ON -DNO_INIT_CONSTRUCTOR=ON \
    -DGBM=OFF -DDEFAULT_ES=2 -DUSE_CCACHE=OFF
cmake --build "$work/gl4es-build" -j "$(nproc)"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -c "$root/src/eduke-launcher.c" -o "$work/eduke-init.o"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-controller.c" -o "$work/eduke-controller.o"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -funwind-tables -c "$root/src/eduke-poll-profile.c" -o "$work/eduke-poll-profile.o"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-locale.c" -o "$work/eduke-locale.o"
make -C "$upstream" -j"$(nproc)" eduke32 \
    CC="$cross"gcc CXX="$cross"g++ AR="$cross"ar RANLIB="$cross"ranlib STRIP= \
    PLATFORM=LINUX ARCH=armv7l NOASM=1 POLYMER=0 USE_OPENGL=1 \
    HAVE_GTK2=0 STARTUP_WINDOW=0 HAVE_FLAC=0 HAVE_VORBIS=0 HAVE_XMP=0 USE_LIBVPX=0 USE_MIMALLOC=0 \
    LTO=0 OPTLEVEL=2 OPTOPT= SDLCONFIG="bash $root/scripts/sdl2-config" PKG_CONFIG=false \
    CUSTOMOPT="-D_GNU_SOURCE -DUSE_GLES2" \
    LDFLAGS="$work/eduke-init.o $work/eduke-controller.o $work/eduke-poll-profile.o $work/eduke-locale.o -Wl,--export-dynamic-symbol=poll -Wl,--export-dynamic-symbol=wl_display_dispatch_queue -static-libgcc -static-libstdc++ -Wl,--disable-new-dtags,-rpath,'\$\$ORIGIN/lib' -Wl,-rpath-link,$WEBOS_SDL/lib -Wl,-rpath-link,$sysroot/usr/lib"
rm -rf "$stage"
mkdir -p "$stage/lib" "$stage/licenses/eduke32" "$stage/licenses/gl4es"
cp "$root/package/eduke-appinfo.json" "$stage/appinfo.json"
python3 "$root/scripts/eduke-icon.py" "$stage/icon.png"
install -m 755 "$upstream/eduke32" "$stage/eduke32"
libgl=$(find "$gl4es/lib" "$work/gl4es-build" -type f \( -name 'libGL.so*' -o -name 'libGL4ES.so*' \) -print -quit)
test -n "$libgl"
cp -L "$libgl" "$stage/lib/libGL4ES.so"
cp -L "$WEBOS_SDL/lib/libSDL2-2.0.so.0" "$stage/lib/"
for lib in "$WEBOS_SDL"/lib/libhelpers.so*; do
    [[ -e "$lib" ]] || continue
    cp -L "$lib" "$stage/lib/"
done
find "$upstream" -maxdepth 3 -type f \( -iname '*license*' -o -iname '*copying*' -o -iname '*gpl*.txt' -o -iname 'buildlic.txt' \) -not -path '*/.git/*' -exec cp {} "$stage/licenses/eduke32/" \;
find "$gl4es" -maxdepth 1 -type f \( -iname '*license*' -o -iname '*copying*' \) -exec cp {} "$stage/licenses/gl4es/" \;
cp "$root/LICENSE" "$stage/licenses/launcher-MIT.txt"
find "$WEBOS_SDL" -maxdepth 2 -type f \( -iname '*license*' -o -iname '*copying*' \) -exec cp {} "$stage/licenses/" \;
printf 'EDuke32 Mobile: https://github.com/emileb/eduke32_mobile/tree/%s\nGL4ES: https://github.com/ptitSeb/gl4es/tree/%s\nSDL: https://github.com/webosbrew/SDL-webOS/tree/%s\n' "$source_rev" "$gl4es_rev" "$sdl_tag" > "$stage/licenses/SOURCES.txt"
"$cross"readelf -h "$stage/eduke32" | tee "$dist/elf.txt"
grep -Eq 'Machine:.*ARM' "$dist/elf.txt"
for path in "$stage/eduke32" "$stage/lib/"*; do
    "$cross"readelf -d "$path"
done >> "$dist/elf.txt"
grep -Fq '$ORIGIN/lib' "$dist/elf.txt"
mkdir -p "$dist/symbols"
for image in "$stage/eduke32" "$stage/lib/libGL4ES.so"; do
    name=$(basename "$image")
    "$cross"nm -n -C "$image" > "$dist/symbols/$name.nm"
    test -s "$dist/symbols/$name.nm"
    "$cross"readelf -lW "$image" > "$dist/symbols/$name.segments"
done
"$cross"strip "$stage/eduke32" "$stage/lib/libGL4ES.so"
ares-package --no-minify --outdir "$dist" "$stage"

# Include corresponding engine source and exact port build instructions.
bundle="$work/eduke-source-bundle"
rm -rf "$bundle"
mkdir -p "$bundle/eduke32" "$bundle/gl4es" "$bundle/port"
git -C "$upstream" archive HEAD | tar -xf - -C "$bundle/eduke32"
cp "$upstream/GNUmakefile" "$bundle/eduke32/"
cp "$upstream/source/imgui/src/imgui_impl_opengl3.cpp" "$bundle/eduke32/source/imgui/src/"
cp "$upstream/source/build/src/"{sdlayer,baselayer}.cpp "$bundle/eduke32/source/build/src/"
cp "$upstream/source/build/include/baselayer.h" "$bundle/eduke32/source/build/include/"
cp "$upstream/source/duke3d/src/"{config,game,menus,premap,screens,sounds}.cpp "$upstream/source/duke3d/src/webos_locale_de.h" "$bundle/eduke32/source/duke3d/src/"
cp "$upstream/source/build/src/"{polymost.cpp,polymost1Frag.glsl} "$bundle/eduke32/source/build/src/"
cp "$upstream/source/build/include/webos_perf.h" "$bundle/eduke32/source/build/include/"
git -C "$gl4es" archive HEAD | tar -xf - -C "$bundle/gl4es"
cp "$gl4es/src/glx/hardext.c" "$bundle/gl4es/src/glx/"
git -C "$root" archive HEAD | tar -xf - -C "$bundle/port"
cp -a "$dist/symbols" "$bundle/symbols"
tar -czf "$dist/eduke32-source.tar.gz" -C "$bundle" .
(cd "$dist" && sha256sum ./*.ipk eduke32-source.tar.gz > SHA256SUMS)
