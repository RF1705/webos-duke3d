#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
work="$root/work"
dist="$root/dist-nnbuild"
sdk="$work/arm-webos-linux-gnueabi_sdk-buildroot"
export WEBOS_SDL="$work/sdl"
upstream="$work/nnbuild"
stage="$work/package-nnbuild"
source_tag=n1.0.100
source_rev=8b3cd1966c92a06944bd136c439c13e432912e57
http="$work/cpp-httplib"
http_rev=adf58bf474fac638160592d6c3f67da4ebc7df20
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
for pair in "yhirose/cpp-httplib:$http:$http_rev" "aabluedragon/nnbuild:$upstream:$source_rev" "ptitSeb/gl4es:$gl4es:$gl4es_rev"; do
    IFS=: read -r repo path rev <<< "$pair"
    if [[ ! -d "$path/.git" ]]; then git clone --no-checkout "https://github.com/$repo.git" "$path"; fi
    git -C "$path" checkout --force --detach "$rev"
    git -C "$path" submodule update --init --recursive
done
/usr/bin/python3 scripts/font.py > "$work/font.h"
g++ -std=c++14 -pthread -Imanager -I"$http" tests/server.cpp -o "$work/storage-test"
python3 tests/storage.py "$work/storage-test"
git -C "$upstream" clean -fdq source
git -C "$upstream" apply "$root/patches/nnbuild-webos.patch"
python3 "$root/scripts/patch-gl4es.py" "$gl4es"
cross="$sdk/bin/arm-webos-linux-gnueabi-"
sysroot=$("$(printf '%sgcc' "$cross")" -print-sysroot)
cmake -S "$gl4es" -B "$work/gl4es-build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=arm \
    -DCMAKE_C_COMPILER="$cross"gcc -DCMAKE_CXX_COMPILER="$cross"g++ \
    -DCMAKE_SYSROOT="$sysroot" -DNOX11=ON -DNO_INIT_CONSTRUCTOR=ON \
    -DGBM=OFF -DDEFAULT_ES=2 -DUSE_CCACHE=OFF
cmake --build "$work/gl4es-build" -j "$(nproc)"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -c "$root/src/nnbuild-launcher.c" -o "$work/nnbuild-init.o"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-controller.c" -o "$work/nnbuild-controller.o"
"$cross"gcc -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-locale.c" -o "$work/nnbuild-locale.o"
"${cross}g++" -std=c++14 -D_FILE_OFFSET_BITS=64 -pthread -Os -I"$WEBOS_SDL/include/SDL2" -I"$http" -I"$work" -c manager/screen.cpp -o "$work/storage.o"
rm -f "$upstream/nnbuild"
make -C "$upstream" -j"$(nproc)" nnbuild obj=obj-arm \
    CC="$cross"gcc CXX="$cross"g++ AR="$cross"ar RANLIB="$cross"ranlib STRIP= \
    PLATFORM=LINUX ARCH=armv7l NOASM=1 POLYMER=0 USE_OPENGL=1 \
    HAVE_GTK2=0 STARTUP_WINDOW=0 HAVE_FLAC=0 USE_LIBVPX=0 USE_MIMALLOC=0 USE_WEBNET=0 \
    WITH_SW=0 WITH_BLOOD=0 WITH_RR=0 WITH_EXHUMED=0 \
    LTO=0 OPTLEVEL=2 OPTOPT= PRETTY_OUTPUT=0 SDLCONFIG="bash $root/scripts/sdl2-config" PKG_CONFIG=false \
    CUSTOMOPT="-D_GNU_SOURCE -DWEBOS_PORT" \
    LDFLAGS="$work/storage.o -pthread $work/nnbuild-init.o $work/nnbuild-controller.o $work/nnbuild-locale.o -static-libgcc -static-libstdc++ -Wl,--disable-new-dtags,-rpath,'\$\$ORIGIN/lib' -Wl,-rpath-link,$WEBOS_SDL/lib -Wl,-rpath-link,$sysroot/usr/lib"
rm -rf "$stage"
mkdir -p "$stage/lib" "$stage/licenses/nnbuild" "$stage/licenses/gl4es"
cp "$root/package/nnbuild-appinfo.json" "$stage/appinfo.json"
cp "$root"/package/nnbuild-icons/*.png "$stage/"
install -m 755 "$upstream/nnbuild" "$stage/nnbuild"
cp "$upstream/eduke32.dat" "$stage/"
libgl=$(find "$gl4es/lib" "$work/gl4es-build" -type f \( -name 'libGL.so*' -o -name 'libGL4ES.so*' \) -print -quit)
test -n "$libgl"
cp -L "$libgl" "$stage/lib/libGL4ES.so"
cp -L "$WEBOS_SDL/lib/libSDL2-2.0.so.0" "$stage/lib/"
for lib in "$WEBOS_SDL"/lib/libhelpers.so*; do
    [[ -e "$lib" ]] || continue
    cp -L "$lib" "$stage/lib/"
done
cp "$upstream/package/common/"{buildlic,gpl-2.0}.txt "$stage/licenses/nnbuild/"
for lib in quicly picotls voidwrap mbedtls; do
    for file in "$upstream/source/$lib/"[Ll][Ii][Cc][Ee][Nn][Ss][Ee]*; do
        cp "$file" "$stage/licenses/nnbuild/$lib-license.txt"
    done
done
find "$gl4es" -maxdepth 1 -type f \( -iname '*license*' -o -iname '*copying*' \) -exec cp {} "$stage/licenses/gl4es/" \;
cp "$http/LICENSE" "$stage/licenses/cpp-httplib.txt"
cp /usr/share/doc/fonts-dejavu-core/copyright "$stage/licenses/font.txt"
cp "$root/LICENSE" "$stage/licenses/launcher-MIT.txt"
find "$WEBOS_SDL" -maxdepth 2 -type f \( -iname '*license*' -o -iname '*copying*' \) -exec cp {} "$stage/licenses/" \;
printf 'NNBuild: https://github.com/aabluedragon/nnbuild/tree/%s (%s)\nGL4ES: https://github.com/ptitSeb/gl4es/tree/%s\nSDL: https://github.com/webosbrew/SDL-webOS/tree/%s\n' "$source_rev" "$source_tag" "$gl4es_rev" "$sdl_tag" > "$stage/licenses/SOURCES.txt"
"$cross"readelf -h "$stage/nnbuild" | tee "$dist/elf.txt"
grep -Eq 'Machine:.*ARM' "$dist/elf.txt"
for path in "$stage/nnbuild" "$stage/lib/"*; do
    "$cross"readelf -d "$path"
done >> "$dist/elf.txt"
grep -Fq '$ORIGIN/lib' "$dist/elf.txt"
mkdir -p "$dist/symbols"
for image in "$stage/nnbuild" "$stage/lib/libGL4ES.so"; do
    name=$(basename "$image")
    "$cross"nm -n -C "$image" > "$dist/symbols/$name.nm"
    test -s "$dist/symbols/$name.nm"
    "$cross"readelf -lW "$image" > "$dist/symbols/$name.segments"
done
"$cross"strip "$stage/nnbuild" "$stage/lib/libGL4ES.so"
ares-package --no-minify --outdir "$dist" "$stage"
python3 "$root/scripts/homebrew-manifest.py" "$stage" "$dist"

# Include corresponding engine source and exact port build instructions.
bundle="$work/nnbuild-source-bundle"
rm -rf "$bundle"
mkdir -p "$bundle/nnbuild" "$bundle/gl4es" "$bundle/port"
git -C "$upstream" archive HEAD | tar -xf - -C "$bundle/nnbuild"
# Not "git apply": below another repository it skips every file without a word.
patch -s -p1 -d "$bundle/nnbuild" < "$root/patches/nnbuild-webos.patch"
test -f "$bundle/nnbuild/source/build/include/webos_polymost_frag.h"
git -C "$gl4es" archive HEAD | tar -xf - -C "$bundle/gl4es"
cp "$gl4es/src/glx/hardext.c" "$bundle/gl4es/src/glx/"
git -C "$root" archive HEAD | tar -xf - -C "$bundle/port"
# Keep scheduled builds reproducible even when the checkout has a newer pin.
cp "$root/scripts/build-nnbuild.sh" "$bundle/port/scripts/"
cp "$root/package/nnbuild-appinfo.json" "$bundle/port/package/"
cp "$http/httplib.h" "$bundle/"
tar -czf "$dist/nnbuild-source.tar.gz" -C "$bundle" .
(cd "$dist" && sha256sum ./*.ipk manifest.json nnbuild-source.tar.gz > SHA256SUMS)
