#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
work="$root/work"
dist="$root/dist"
sdk="$work/arm-webos-linux-gnueabi_sdk-buildroot"
export WEBOS_SDL="$work/sdl"
upstream="$work/jfduke3d"
stage="$work/package"
source_rev=1f319c7c1c4914c0595b00943fa2e3fa68c0c67b
sdk_tag=webos-a38c582
sdl_tag=release-2.30.12-webos.5
sdl_archive=SDL2-2.30.12-webos.tar.gz
mkdir -p "$work" "$dist"
# Single native GLES2/Polymost build, including the upstream runtime fallback.
gl=12; polymost=1; width=1920; height=1080; bpp=32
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
if [[ ! -d "$upstream/.git" ]]; then
    git clone --no-checkout https://github.com/jonof/jfduke3d.git "$upstream"
fi
git -C "$upstream" checkout --detach "$source_rev"
git -C "$upstream" submodule update --init --recursive

# SDL-webOS 2.30 exposes the LG Back key as SDL_SCANCODE_WEBOS_BACK (482).
# JFBuild polls key state: webOS may deliver press and release together.
# Emit a short Escape pulse for remote Back, without changing keyboard Escape.
git -C "$upstream/jfbuild" show HEAD:src/sdlayer2.c | python3 -c '
import sys
text = sys.stdin.read()
anchor = "\t\t\t\tcode = keytranslation[ev.key.keysym.scancode].normal;"
replacement = ("\t\t\t\t/* webOS Back press is an Escape pulse, even for paired SDL events. */\n"
               "\t\t\t\tif (ev.key.keysym.scancode == SDL_SCANCODE_WEBOS_BACK ||\n"
               "\t\t\t\t    ev.key.keysym.scancode == SDL_SCANCODE_AC_BACK) {\n"
               "\t\t\t\t\tif (ev.type == SDL_KEYUP || ev.key.repeat || webos_back_pending) break;\n"
               "\t\t\t\t\tbuildprintf(\"webOS Back scancode=%d -> Escape pulse\\n\", (int)ev.key.keysym.scancode);\n"
               "\t\t\t\t\tev.key.keysym.scancode = SDL_SCANCODE_ESCAPE;\n"
               "\t\t\t\t\tev.key.keysym.sym = SDLK_ESCAPE;\n"
               "\t\t\t\t\twebos_back_release = ev;\n"
               "\t\t\t\t\twebos_back_release.type = webos_back_release.key.type = SDL_KEYUP;\n"
               "\t\t\t\t\twebos_back_release.key.state = SDL_RELEASED;\n"
               "\t\t\t\t\twebos_back_release.key.repeat = 0;\n"
               "\t\t\t\t\twebos_back_until = SDL_GetTicks() + 120;\n"
               "\t\t\t\t\twebos_back_pending = 1;\n"
               "\t\t\t\t}\n" + anchor)
if text.count(anchor) != 1:
    sys.exit("JFBuild Back key patch anchor not found exactly once")
text = text.replace(anchor, replacement, 1)
def replace_once(old, new):
    global text
    if text.count(old) != 1:
        sys.exit("JFBuild webOS patch anchor not found exactly once: " + old)
    text = text.replace(old, new, 1)

# Deliver a delayed key-up through the existing keyboard path, not through an
# SDL timer thread or an artificial keyboard state held indefinitely.
replace_once("\tint eattextinput = 0;\n\n\twhile (SDL_PollEvent(&ev)) {",
             "\tint eattextinput = 0;\n"
             "\tstatic int webos_back_pending;\n"
             "\tstatic Uint32 webos_back_until;\n"
             "\tstatic SDL_Event webos_back_release;\n\n"
             "\tfor (;;) {\n"
             "\t\tif (webos_back_pending && SDL_TICKS_PASSED(SDL_GetTicks(), webos_back_until)) {\n"
             "\t\t\tev = webos_back_release;\n"
             "\t\t\twebos_back_pending = 0;\n"
             "\t\t} else if (!SDL_PollEvent(&ev)) break;")

# Prepare the native app in the actual executable before SDL registers it.
replace_once("int main(int argc, char *argv[])\n{\n\tint r;",
             "extern int webos_prepare(int *, char ***);\n\nint main(int argc, char *argv[])\n{\n\tint r;\n\n\tif (webos_prepare(&argc, &argv)) return 1;")
# Desktop compositors do not need an exclusive display mode switch.
replace_once("\t\tn = SDL_GetNumDisplayModes(displays[i].index);\n\t\tfor (int j=0; j<n; j++) {\n\t\t\tSDL_DisplayMode mode;\n\t\t\tSDL_GetDisplayMode(displays[i].index, j, &mode);\n\t\t\tif (SDL_BITSPERPIXEL(mode.format) <= 8) continue;\n\t\t\taddvalidmode(mode.w, mode.h, SDL_BITSPERPIXEL(mode.format), 1, i, mode.refresh_rate, j);\n\t\t}",
             "\t\t/* webOS Wayland exposes the desktop surface, not exclusive modes. */\n\t\taddvalidmode(displays[i].mode.w, displays[i].mode.h, 32, 1, i, 0, -1);\n\t\tbuildprintf(\"webOS desktop mode: %dx%d\\n\", displays[i].mode.w, displays[i].mode.h);")
replace_once("int i, n, maxx, maxy;", "int i, maxx, maxy;")
replace_once("if (bitspp > 8) flags |= SDL_WINDOW_FULLSCREEN;\n\t\t\telse flags |= SDL_WINDOW_FULLSCREEN_DESKTOP;", "flags |= SDL_WINDOW_FULLSCREEN_DESKTOP;")
replace_once("} else if ((fullsc&255) && bitspp>8) {\n\t\t\tSDL_DisplayMode mode;\n\t\t\tif (SDL_GetDisplayMode(displays[display].index, validmode[modenum].extra, &mode) == 0) {\n\t\t\t\tif (SDL_SetWindowDisplayMode(sdl_window, &mode) < 0) {\n\t\t\t\t\tbuildprintf(\"Error setting window display mode: %s\\n\", SDL_GetError());\n\t\t\t\t}\n\t\t\t}\n\t\t}", "}")
# Enable the same Nintendo SNES joystick and LED workaround as SonicWebMania.
replace_once("static SDL_GameController *controller = NULL;", "static SDL_GameController *controller = NULL;\nextern void webos_controller_hints(void);\nextern void webos_controller_mappings(void);\nextern int webos_controller_is_snes(SDL_GameController *);\nextern int webos_controller_is_xbox(SDL_GameController *);\nint webos_xbox_active(void) { return webos_controller_is_xbox(controller); }\nextern void webos_controller_led(SDL_GameController *);\nextern void webos_controller_stop(void);\nint webos_snes_active(void) {\n    int snes = webos_controller_is_snes(controller);\n    if (controller) buildprintf(\"webOS controller profile: %s (%s)\\n\", SDL_GameControllerName(controller), snes ? \"SNES\" : (webos_xbox_active() ? \"Xbox\" : \"standard\"));\n    if (webos_xbox_active()) {\n        char *mapping = SDL_GameControllerMapping(controller);\n        if (mapping) { buildprintf(\"webOS Xbox SDL mapping: %s\\n\", mapping); SDL_free(mapping); }\n    }\n    return snes;\n}")
replace_once("\tbuildkeytranslationtable();", "\twebos_controller_hints();\n\tbuildkeytranslationtable();")
replace_once("\t\t// Load an available controller mappings file.", "\t\twebos_controller_mappings();\n\t\t// Load an available controller mappings file.")
replace_once("\t\t\t\tbuildprintf(\"Using controller %s\\n\", SDL_GameControllerName(controller));", "\t\t\t\tbuildprintf(\"Using controller %s\\n\", SDL_GameControllerName(controller));\n\t\t\t\tSDL_GameControllerSetPlayerIndex(controller, 0);\n\t\t\t\twebos_controller_led(controller);")
replace_once("\tuninitmouse();\n\n\tif (controller)", "\tuninitmouse();\n\twebos_controller_stop();\n\n\tif (controller)")
replace_once("\tsampletimer();\n\tstartwin_idle(NULL);", "\twebos_controller_led(controller);\n\tsampletimer();\n\tstartwin_idle(NULL);")
replace_once("\t\t\tcase SDL_CONTROLLERAXISMOTION:\n\t\t\t\tif (appactive) {", "\t\t\tcase SDL_CONTROLLERAXISMOTION:\n\t\t\t\tif (appactive && controller && ev.caxis.which == SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(controller))) {")
replace_once("\t\t\tcase SDL_CONTROLLERBUTTONUP:\n\t\t\t\tif (appactive) {", "\t\t\tcase SDL_CONTROLLERBUTTONUP:\n\t\t\t\tif (appactive && controller && ev.cbutton.which == SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(controller))) {")
replace_once("\t\t\t\t\tif (!controller) {\n\t\t\t\t\t\tcontroller = SDL_GameControllerOpen(i);\n\t\t\t\t\t}\n\t\t\t\t}", "\t\t\t\t\tif (!controller) {\n\t\t\t\t\t\tcontroller = SDL_GameControllerOpen(i);\n\t\t\t\t\t}\n\t\t\t\t} else {\n\t\t\t\t\tconst char *name = SDL_JoystickNameForIndex(i);\n\t\t\t\t\tbuildprintf(\"  - %s (no SDL gamepad mapping)\\n\", name ? name : \"Unknown joystick\");\n\t\t\t\t}")
sys.stdout.write(text)
' > "$upstream/jfbuild/src/sdlayer2.c"

# GLSL ES fragment shaders require an explicit default float precision.
git -C "$upstream/jfbuild" show HEAD:src/glbuild_fs.glsl | sed '/^#ifdef GL_ES$/a\precision mediump float;' > "$upstream/jfbuild/src/glbuild_fs.glsl"
grep -Fxq 'precision mediump float;' "$upstream/jfbuild/src/glbuild_fs.glsl"

# Change only the upstream first-run display defaults, not saved settings.
# Generate from the pinned revision each time for repeatable builds.
git -C "$upstream" show HEAD:src/config.c | sed \
  -e "s/^int32 ScreenWidth = 640;$/int32 ScreenWidth = $width;/" \
  -e "s/^int32 ScreenHeight = 480;$/int32 ScreenHeight = $height;/" \
  -e "s/^int32 ScreenBPP = 8;$/int32 ScreenBPP = $bpp;/" > "$upstream/src/config.c"
grep -Fxq "int32 ScreenWidth = $width;" "$upstream/src/config.c"
grep -Fxq "int32 ScreenHeight = $height;" "$upstream/src/config.c"
grep -Fxq "int32 ScreenBPP = $bpp;" "$upstream/src/config.c"

# Apply a one-time digital controller profile, keeping all later user mappings.
python3 - "$upstream/src/config.c" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
text = p.read_text()
def replace_once(old, new):
    global text
    if text.count(old) != 1:
        sys.exit("SNES config patch anchor not found exactly once: " + old)
    text = text.replace(old, new, 1)
replace_once("void CONFIG_SetupJoystick( void )", "static int32 webos_snes_preset;\nextern int webos_snes_active(void);\n\nstatic void CONFIG_WebOSSNESDefaults(void)\n{\n    const char *buttons[] = {\"Fire\", \"Jump\", \"Open\", \"Crouch\", \"Map\", \"\", \"Show_Menu\", \"\", \"\", \"Strafe_Left\", \"Strafe_Right\", \"Move_Forward\", \"Move_Backward\", \"Turn_Left\", \"Turn_Right\"};\n    int i;\n    if (!webos_snes_active()) return;\n    if (webos_snes_preset >= 2) return;\n    if (webos_snes_preset == 1) {\n        /* Repair a saved classic D-pad only, not a customised controller. */\n        const char *legacy[] = {\"Aim_Up\", \"Aim_Down\", \"Look_Left\", \"Look_Right\"};\n        int classic = 1;\n        for (i=0; i<4; ++i)\n            if (JoystickFunctions[joybutton_DpadUp+i][0] != CONFIG_FunctionNameToNum(legacy[i]))\n                classic = 0;\n        if (classic) {\n            for (i=joybutton_DpadUp; i<=joybutton_DpadRight; ++i) {\n                JoystickFunctions[i][0] = CONFIG_FunctionNameToNum(buttons[i]);\n                JoystickFunctions[i][1] = -1;\n                CONTROL_MapButton(JoystickFunctions[i][0], i, FALSE, controldevice_joystick);\n                CONTROL_MapButton(-1, i, TRUE, controldevice_joystick);\n            }\n            buildprintf(\"webOS SNES: repaired classic D-pad mapping\\n\");\n        }\n        webos_snes_preset = 2;\n        return;\n    }\n    CONFIG_SetJoystickDefaults(CONFIG_DEFAULTS_CLASSIC);\n    for (i=0; i<(int)(sizeof(buttons)/sizeof(buttons[0])); ++i) {\n        JoystickFunctions[i][0] = CONFIG_FunctionNameToNum(buttons[i]);\n        JoystickFunctions[i][1] = -1;\n        CONTROL_MapButton(JoystickFunctions[i][0], i, FALSE, controldevice_joystick);\n        CONTROL_MapButton(-1, i, TRUE, controldevice_joystick);\n    }\n    for (i=0; i<MAXJOYAXES; ++i) {\n        JoystickDigitalFunctions[i][0] = JoystickDigitalFunctions[i][1] = -1;\n        CONTROL_MapDigitalAxis(i, -1, 0, controldevice_joystick);\n        CONTROL_MapDigitalAxis(i, -1, 1, controldevice_joystick);\n    }\n    JoystickDigitalFunctions[4][1] = CONFIG_FunctionNameToNum(\"Previous_Weapon\");\n    JoystickDigitalFunctions[5][1] = CONFIG_FunctionNameToNum(\"Next_Weapon\");\n    CONTROL_MapDigitalAxis(4, JoystickDigitalFunctions[4][1], 1, controldevice_joystick);\n    CONTROL_MapDigitalAxis(5, JoystickDigitalFunctions[5][1], 1, controldevice_joystick);\n    UseJoystick = 1;\n    webos_snes_preset = 2;\n    buildprintf(\"webOS SNES: applied movement D-pad preset\\n\");\n}\n\nvoid CONFIG_SetupJoystick( void )")
replace_once("   int32 scale;\n\n   if (scripthandle < 0) return;", "   int32 scale;\n\n   if (scripthandle < 0) { CONFIG_WebOSSNESDefaults(); return; }\n   SCRIPT_GetNumber(scripthandle, \"Controls\", \"WebOSSNESPreset\", &webos_snes_preset);")
replace_once("   }\n\n/*\n===================\n=\n= CONFIG_ReadSetup", "   CONFIG_WebOSSNESDefaults();\n   if (webos_snes_preset) {\n       buildprintf(\"webOS SNES D-pad: up=%d down=%d left=%d right=%d\\n\",\n                  JoystickFunctions[joybutton_DpadUp][0], JoystickFunctions[joybutton_DpadDown][0],\n                  JoystickFunctions[joybutton_DpadLeft][0], JoystickFunctions[joybutton_DpadRight][0]);\n   }\n   }\n\n/*\n===================\n=\n= CONFIG_ReadSetup")
replace_once("    SCRIPT_PutNumber( scripthandle, \"Controls\",\"UseJoystick\",UseJoystick,false,false);", "    SCRIPT_PutNumber( scripthandle, \"Controls\",\"UseJoystick\",UseJoystick,false,false);\n    SCRIPT_PutNumber( scripthandle, \"Controls\",\"WebOSSNESPreset\",webos_snes_preset,false,false);")
replace_once("static int32 webos_snes_preset;", "static const char *webos_joystick_section = \"Controls\";\nextern int webos_xbox_active(void);\nint webos_xbox_controls(void) { return !strcmp(webos_joystick_section, \"Controls Xbox\"); }\nstatic int32 webos_xbox_look_preset;\n#define WEBOS_XBOX_MOVE 20480\n#define WEBOS_XBOX_LOOK_X 8192\n#define WEBOS_XBOX_LOOK_Y (-8192)\n\nstatic void CONFIG_WebOSXboxDefaults(void)\n{\n    int i;\n    CONFIG_SetJoystickDefaults(CONFIG_DEFAULTS_MODERN);\n    JoystickFunctions[joybutton_Y][0] = CONFIG_FunctionNameToNum(\"Quick_Kick\");\n    JoystickFunctions[joybutton_LeftStick][0] = CONFIG_FunctionNameToNum(\"AutoRun\");\n    JoystickFunctions[joybutton_RightStick][0] = CONFIG_FunctionNameToNum(\"Center_View\");\n    for (i=0; i<MAXJOYBUTTONS; ++i)\n        CONTROL_MapButton(JoystickFunctions[i][0], i, FALSE, controldevice_joystick);\n    JoystickDigitalFunctions[4][1] = CONFIG_FunctionNameToNum(\"Run\");\n    CONTROL_MapDigitalAxis(4, JoystickDigitalFunctions[4][1], 1, controldevice_joystick);\n    for (i=0; i<4; ++i) {\n        JoystickAnalogueDead[i] = 4096;\n        CONTROL_SetJoyAxisDead(i, JoystickAnalogueDead[i]);\n    }\n    JoystickAnalogueScale[0] = WEBOS_XBOX_MOVE;\n    JoystickAnalogueScale[1] = WEBOS_XBOX_MOVE;\n    JoystickAnalogueScale[2] = WEBOS_XBOX_LOOK_X;\n    JoystickAnalogueScale[3] = WEBOS_XBOX_LOOK_Y;\n    for (i=0; i<4; ++i)\n        CONTROL_SetAnalogAxisScale(i, JoystickAnalogueScale[i], controldevice_joystick);\n    webos_xbox_look_preset = 2;\n    UseJoystick = 1;\n    buildprintf(\"webOS Xbox: twin-stick profile active\\n\");\n}\n\nstatic int32 webos_snes_preset;")
replace_once("   if (scripthandle < 0) { CONFIG_WebOSSNESDefaults(); return; }\n   SCRIPT_GetNumber(scripthandle, \"Controls\", \"WebOSSNESPreset\", &webos_snes_preset);", "   if (webos_xbox_active()) {\n       webos_joystick_section = \"Controls Xbox\";\n       CONFIG_WebOSXboxDefaults();\n   }\n   if (scripthandle < 0) { CONFIG_WebOSSNESDefaults(); return; }\n   SCRIPT_GetNumber(scripthandle, \"Controls\", \"WebOSSNESPreset\", &webos_snes_preset);\n   if (webos_xbox_active()) {\n       SCRIPT_GetNumber(scripthandle, webos_joystick_section, \"UseJoystick\", &UseJoystick);\n       webos_xbox_look_preset = 0;\n       SCRIPT_GetNumber(scripthandle, webos_joystick_section, \"LookPreset\", &webos_xbox_look_preset);\n   }")
# Keep each joystick's bindings in its own section. Preserve the existing
# Controls section for SNES and other controllers, including the SNES marker.
start = text.index("void CONFIG_SetupJoystick( void )")
end = text.index("= CONFIG_ReadSetup", start)
part = text[start:end]
part = part.replace('scripthandle,"Controls", str', 'scripthandle,webos_joystick_section, str')
part = part.replace('scripthandle, "Controls", str', 'scripthandle, webos_joystick_section, str')
text = text[:start] + part + text[end:]
start = text.index('    for (dummy=0;dummy<MAXJOYBUTTONS;dummy++)')
end = text.index('    SCRIPT_PutString( scripthandle, "Comm Setup","PlayerName"', start)
part = text[start:end]
part = part.replace('scripthandle,"Controls", buf', 'scripthandle,webos_joystick_section, buf')
part = part.replace('scripthandle, "Controls", buf', 'scripthandle, webos_joystick_section, buf')
text = text[:start] + part + text[end:]
replace_once("    SCRIPT_PutNumber( scripthandle, \"Controls\",\"UseJoystick\",UseJoystick,false,false);", "    SCRIPT_PutNumber( scripthandle, webos_joystick_section,\"UseJoystick\",UseJoystick,false,false);")
replace_once("   if (webos_snes_preset) {\n       buildprintf(\"webOS SNES D-pad:", "   if (webos_snes_active() && webos_snes_preset) {\n       buildprintf(\"webOS SNES D-pad:")
# Update existing Xbox configs only where the previous default sensitivity
# is still present. A version marker prevents changing later custom settings.
start = text.index("void CONFIG_SetupJoystick( void )")
end = text.index("= CONFIG_ReadSetup", start)
part = text[start:end]
anchor = "   for (i=0;i<MAXJOYBUTTONS;i++)\n      {\n         CONTROL_MapButton"
if part.count(anchor) != 1:
    sys.exit("Xbox look migration anchor not found exactly once")
part = part.replace(anchor, """   if (webos_xbox_active() && webos_xbox_look_preset < 2) {
       if (JoystickAnalogueAxes[0] == CONFIG_AnalogNameToNum("analog_strafing") &&
           JoystickAnalogueScale[0] == 65536)
           JoystickAnalogueScale[0] = WEBOS_XBOX_MOVE;
       if (JoystickAnalogueAxes[1] == CONFIG_AnalogNameToNum("analog_moving") &&
           JoystickAnalogueScale[1] == 65536)
           JoystickAnalogueScale[1] = WEBOS_XBOX_MOVE;
       if (JoystickAnalogueAxes[2] == CONFIG_AnalogNameToNum("analog_turning") &&
           (JoystickAnalogueScale[2] == 65536 || JoystickAnalogueScale[2] == 16384))
           JoystickAnalogueScale[2] = WEBOS_XBOX_LOOK_X;
       if (JoystickAnalogueAxes[3] == CONFIG_AnalogNameToNum("analog_lookingupanddown") &&
           (JoystickAnalogueScale[3] == 65536 || JoystickAnalogueScale[3] == -16384))
           JoystickAnalogueScale[3] = WEBOS_XBOX_LOOK_Y;
       webos_xbox_look_preset = 2;
   }

""" + anchor, 1)
text = text[:start] + part + text[end:]
replace_once("    SCRIPT_PutNumber( scripthandle, webos_joystick_section,\"UseJoystick\",UseJoystick,false,false);", "    SCRIPT_PutNumber( scripthandle, webos_joystick_section,\"UseJoystick\",UseJoystick,false,false);\n    if (!strcmp(webos_joystick_section, \"Controls Xbox\"))\n        SCRIPT_PutNumber(scripthandle, webos_joystick_section, \"LookPreset\", webos_xbox_look_preset, false, false);")
p.write_text(text)
PY

# Localise only generic UI labels, leaving the original GRP and episode text alone.
git -C "$upstream" show HEAD:src/menues.c > "$upstream/src/menues.c"
python3 "$root/scripts/translate-menus.py" "$upstream/src/menues.c" "$root/src/webos-locale.c"

# Keep the analog Xbox walking speed at the same maximum as keyboard walking.
# The Run action (LT/autorun) doubles the analog movement, as it does for keys.
git -C "$upstream" show HEAD:src/player.c | python3 -c '
import sys
text = sys.stdin.read().replace("\r\n", "\n")
def replace_once(old, new):
    global text
    if text.count(old) != 1:
        sys.exit("Xbox analog movement patch anchor not found exactly once: " + old)
    text = text.replace(old, new, 1)
replace_once("void getinput(short snum)\n", "extern int webos_xbox_controls(void);\n\nvoid getinput(short snum)\n")
replace_once("    svel -= info.dx;\n    vel = -info.dz;",
             "    if (webos_xbox_controls() && running) {\n"
             "        info.dx *= 2;\n"
             "        info.dz *= 2;\n"
             "    }\n"
             "    svel -= info.dx;\n    vel = -info.dz;")
sys.stdout.write(text)
' > "$upstream/src/player.c"

cross="$sdk/bin/arm-webos-linux-gnueabi-"
sysroot=$("${cross}gcc" -print-sysroot)
# The webOS SDK uses older glibc headers that do not honor _DEFAULT_SOURCE.
# Verify the required declarations with the actual target compiler.
printf '%s\n' '#include <stdio.h>' '#include <sys/stat.h>' '#include <dirent.h>' 'int probe(FILE *f, DIR *d) { struct stat st; return fileno(f) + fstatat(dirfd(d), ".", &st, 0) + S_IFDIR + S_IFREG + S_IFLNK; }' | \
  "${cross}gcc" -D_GNU_SOURCE -std=c99 -Werror -x c -c -o "$work/posix-probe.o" -
# Link the native startup helper into the executable named by appinfo.json.
"${cross}gcc" -std=c99 -O2 -Wall -Wextra -Werror -c "$root/src/launcher.c" -o "$work/webos-init.o"
"${cross}gcc" -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-controller.c" -o "$work/webos-controller.o"
"${cross}gcc" -std=c99 -O2 -Wall -Wextra -Werror -I"$WEBOS_SDL/include/SDL2" -c "$root/src/webos-locale.c" -o "$work/webos-locale.o"
# Avoid stale engine objects after platform changes.
make_flags=(CC="${cross}gcc" CXX="${cross}g++" AR="${cross}ar" RANLIB="${cross}ranlib"
  HOSTCC=gcc HOSTCXX=g++ SDL2CONFIG="bash $root/scripts/sdl2-config" PKGCONFIG=false
  WITHOUT_GTK=1 USE_ASM=0 USE_POLYMOST="$polymost" USE_OPENGL="$gl"
  CPPFLAGS="-D_GNU_SOURCE" CFLAGS="-O2" CXXFLAGS="-O2" HOSTCXXFLAGS="-O2"
  LDFLAGS="$work/webos-init.o $work/webos-controller.o $work/webos-locale.o -static-libgcc -static-libstdc++ -Wl,--disable-new-dtags,-rpath,'\$\$ORIGIN/lib' -Wl,-rpath-link,$WEBOS_SDL/lib -Wl,-rpath-link,$sysroot/usr/lib")
make -C "$upstream" "${make_flags[@]}" veryclean
make -C "$upstream" "${make_flags[@]}" -j"$(nproc)" duke3d

rm -rf "$stage"
mkdir -p "$stage/lib" "$stage/licenses"
cp "$root/package/appinfo.json" "$stage/"
python3 "$root/scripts/icon.py" "$stage/icon.png"
install -m 755 "$upstream/duke3d" "$stage/duke3d"
cp -L "$WEBOS_SDL/lib/libSDL2-2.0.so.0" "$stage/lib/"
# Bundle only SDL companion libraries shipped in its release; system libs stay on the TV.
for lib in "$WEBOS_SDL"/lib/libhelpers.so*; do
    [[ -e "$lib" ]] || continue
    cp -L "$lib" "$stage/lib/"
done
for component in . jfbuild jfmact jfaudiolib; do
    [[ "$component" == . ]] && name=jfduke3d || name=$component
    mkdir -p "$stage/licenses/$name"
    find "$upstream/$component" -maxdepth 1 -type f \( -iname '*license*' -o -iname '*copying*' -o -iname '*gpl*' -o -iname '*lic.txt' \) -exec cp {} "$stage/licenses/$name/" \;
done
cp "$root/LICENSE" "$stage/licenses/launcher-MIT.txt"
find "$WEBOS_SDL" -maxdepth 2 -type f \( -iname '*license*' -o -iname '*copying*' \) -exec cp {} "$stage/licenses/" \;
printf 'JFDuke3D source: https://github.com/jonof/jfduke3d/tree/%s\nSDL: https://github.com/webosbrew/SDL-webOS/tree/%s\nSDK: %s\n' "$source_rev" "$sdl_tag" "$sdk_tag" > "$stage/licenses/SOURCES.txt"
"${cross}readelf" -h "$stage/duke3d" | tee "$dist/elf.txt"
grep -Eq 'Machine:.*ARM' "$dist/elf.txt"
for path in "$stage/duke3d" "$stage/lib/"*; do
    echo "=== $(basename "$path") ==="
    "${cross}readelf" -d "$path"
done >> "$dist/elf.txt"
grep -Fq '$ORIGIN/lib' "$dist/elf.txt"
"${cross}strip" "$stage/duke3d"
ares-package --no-minify --outdir "$dist" "$stage"
# Provide corresponding upstream source (including pinned submodules) with the CI artifact.
git -C "$upstream" submodule status --recursive > "$dist/upstream-submodules.txt"
src_bundle="$work/source-bundle"
rm -rf "$src_bundle"
mkdir -p "$src_bundle"
git -C "$upstream" archive HEAD | tar -xf - -C "$src_bundle"
# Include the actual platform-specific display defaults used in the binary.
cp "$upstream/src/config.c" "$src_bundle/src/config.c"
cp "$upstream/src/menues.c" "$src_bundle/src/menues.c"
cp "$upstream/src/player.c" "$src_bundle/src/player.c"
for component in jfbuild jfmact jfaudiolib; do
    mkdir -p "$src_bundle/$component"
    git -C "$upstream/$component" archive HEAD | tar -xf - -C "$src_bundle/$component"
done
# Include the modified webOS platform input layer in the corresponding source.
cp "$upstream/jfbuild/src/sdlayer2.c" "$src_bundle/jfbuild/src/sdlayer2.c"
cp "$upstream/jfbuild/src/glbuild_fs.glsl" "$src_bundle/jfbuild/src/glbuild_fs.glsl"
cp "$root/src/launcher.c" "$src_bundle/webos-init.c"
cp "$root/src/webos-controller.c" "$src_bundle/webos-controller.c"
cp "$root/src/webos-locale.c" "$src_bundle/webos-locale.c"
cp "$root/scripts/translate-menus.py" "$src_bundle/translate-menus.py"
cp "$root/scripts/build.sh" "$src_bundle/webos-build.sh"
tar -czf "$dist/jfduke3d-source.tar.gz" -C "$src_bundle" .
(cd "$dist" && sha256sum ./*.ipk jfduke3d-source.tar.gz > SHA256SUMS)
