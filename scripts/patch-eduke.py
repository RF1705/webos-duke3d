#!/usr/bin/env python3
"""Apply checked webOS changes to the pinned EDuke32 mobile tree."""
from pathlib import Path
import sys
root = Path(sys.argv[1])
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
replacements = [
  [
    "int main(int argc, char *argv[])\n#endif\n{\n#ifdef _WIN32",
    "int main(int argc, char *argv[])\n#endif\n{\n    if (webos_eduke_prepare(&argc, &argv)) return 1;\n    webos_controller_hints();\n#ifdef _WIN32"
  ],
  [
    "#include <signal.h>",
    "#include <signal.h>\nextern \"C\" int webos_eduke_prepare(int *, char ***);\nextern \"C\" void webos_controller_hints(void);\nextern \"C\" void webos_controller_mappings(void);"
  ],
  [
    "    for (i = 0; i < SDL_GetNumDisplayModes(display); i++)\n    {\n        SDL_GetDisplayMode(display, i, &dispmode);",
    "    for (i = 0; i < 1; i++)\n    {\n        if (SDL_GetDesktopDisplayMode(display, &dispmode)) break;"
  ],
  [
    "SDL_GetDisplayMode(display, 0, &dispmode);",
    "SDL_GetDesktopDisplayMode(display, &dispmode);"
  ],
  [
    "SDL_SetWindowFullscreen(sdl_window, SDL_WINDOW_FULLSCREEN)",
    "SDL_SetWindowFullscreen(sdl_window, SDL_WINDOW_FULLSCREEN_DESKTOP)"
  ],
  [
    "                auto const &sc = ev.key.keysym.scancode;",
    "                auto sc = ev.key.keysym.scancode;\n                if (sc == SDL_SCANCODE_WEBOS_BACK || sc == SDL_SCANCODE_AC_BACK)\n                    sc = SDL_SCANCODE_ESCAPE;"
  ],
  [
    "void joyScanDevices()\n{",
    "void joyScanDevices()\n{\n    webos_controller_mappings();"
  ],
  [
    "if ((controller = SDL_GameControllerOpen(i)))\n            {",
    "if ((controller = SDL_GameControllerOpen(i)))\n            {\n                SDL_GameControllerSetPlayerIndex(controller, 0);"
  ],
  [
    "        void (*initialize_gl4es)(void)  =   (void (*)(void))(dlsym(h, \"initialize_gl4es\"));\n        initialize_gl4es();",
    "        if (!h) { LOG_F(ERROR, \"GL4ES load failed: %s\", dlerror()); return nullptr; }\n        void (*initialize_gl4es)(void) = (void (*)(void))(dlsym(h, \"initialize_gl4es\"));\n        if (!initialize_gl4es) { LOG_F(ERROR, \"GL4ES initializer missing\"); dlclose(h); h = nullptr; return nullptr; }\n        initialize_gl4es();"
  ],
  [
    "        gladLoadGLLoader(PosixGetProcAddressMobile);",
    "        if (!nogl && !gladLoadGLLoader(PosixGetProcAddressMobile)) nogl = 1;"
  ],
  [
    "    if (fs)\n    {\n        SDL_DisplayMode dispmode = { 0, x, y, maxrefreshfreq, nullptr }, newmode;\n\n        if (SDL_GetClosestDisplayMode(newdisplayindex, &dispmode, &newmode) == nullptr)\n        {\n            LOG_F(ERROR, \"Unable to find a fullscreen video mode suitable for or similar to %dx%d at %dHz: %s.\", x, y, maxrefreshfreq, SDL_GetError());\n            return -1;\n        }\n        else\n        {\n            if (SDL_SetWindowDisplayMode(sdl_window, &newmode))\n            {\n                LOG_F(ERROR, \"Unable to set video mode: %s.\", SDL_GetError());\n                return -1;\n            }\n            else\n                refreshfreq = newmode.refresh_rate;\n        }\n    }\n\n",
    "    if (fs)\n    {\n        SDL_DisplayMode mode;\n        if (SDL_GetDesktopDisplayMode(newdisplayindex, &mode) == 0)\n            refreshfreq = mode.refresh_rate;\n    }\n\n"
  ]
]
for old, new in replacements:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)
p = root / "source/duke3d/src/config.cpp"
text = p.read_text()
for old, new in [("ud.setup.xdim = 1024;", "ud.setup.xdim = 1920;"),
                 ("ud.setup.ydim = 768;", "ud.setup.ydim = 1080;")]:
    if text.count(old) != 1:
        raise SystemExit("Unexpected first-run config: " + old)
    text = text.replace(old, new, 1)
p.write_text(text)

# Mobile Polymost embeds both shaders directly in polymost.cpp; do not
# generate another pair of definitions via the desktop makefile.
# Linux also links FLAC unconditionally upstream even with HAVE_FLAC=0.
p = root / "GNUmakefile"
text = p.read_text()
for old, new in [
  [
    "    $(call getfiltered,engine,*.cpp) \\\n    polymost1Frag.glsl \\\n    polymost1Vert.glsl \\\n",
    "    $(call getfiltered,engine,*.cpp)\n"
  ],
  [
    "ifeq ($(SUBPLATFORM),LINUX)\n    LIBS += -lFLAC -lasound\nendif",
    "ifeq ($(SUBPLATFORM),LINUX)\n    ifneq (0,$(HAVE_FLAC))\n        LIBS += -lFLAC\n    endif\n    LIBS += -lasound\nendif"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 makefile patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Mobile ImGui selects ES2 but directly references GL symbols. Use the same
# GLAD dispatch table initialized by the engine's GL4ES loader instead.
p = root / "source/imgui/src/imgui_impl_opengl3.cpp"
text = p.read_text()
for old, new in [
  [
    "// GL includes\n#if defined(IMGUI_IMPL_OPENGL_ES2)",
    "// GL includes\n#if defined(USE_GLES2) && defined(IMGUI_IMPL_OPENGL_ES2)\n// webOS: share the engine's initialized GLAD/GL4ES dispatch table.\n// Keep the ES2 render path, not the native GLES driver's direct symbols.\n#include \"glad/glad.h\"\n#undef GL_UNPACK_ROW_LENGTH\n#undef GL_CLIP_ORIGIN\n#elif defined(IMGUI_IMPL_OPENGL_ES2)"
  ],
  [
    "    bd->GlProfileIsES2 = true;\n    IM_UNUSED(gl_version_str);",
    "    bd->GlProfileIsES2 = true;\n    glGetIntegerv(GL_MAX_TEXTURE_SIZE, &bd->MaxTextureSize);\n    IM_UNUSED(gl_version_str);"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 ImGui patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)
