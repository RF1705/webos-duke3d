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

# Lightweight timings and a stall watchdog, without changing resolution or GL settings.
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
for old, new in [
  [
    "void videoShowFrame(int32_t w)\n{",
    "// webOS runtime profiling: keep 1080p and rendering behaviour unchanged.\n// Main thread writes counters; watchdog only reads atomic phase markers.\nenum WebosPhase { WP_BETWEEN, WP_PRESENT, WP_EVENTS, WP_IMGUI, WP_FINISH, WP_SWAP, WP_RESET };\nstatic const char *const webos_phase_names[] = {\n    \"between frames\", \"present\", \"events\", \"ImGui\", \"glFinish\", \"SDL_GL_SwapWindow\", \"renderer reset\"\n};\nstatic SDL_atomic_t webos_phase, webos_phase_since, webos_last_frame, webos_profile_stop;\nstatic uint64_t webos_swap_ticks, webos_finish_ticks, webos_event_ticks, webos_present_ticks;\nstatic uint64_t webos_swap_max, webos_frame_max, webos_last_present, webos_sample_start;\nstatic unsigned webos_frames;\nstatic bool webos_profile_started;\n\nstatic int webos_profile_watchdog(void *)\n{\n    while (!SDL_AtomicGet(&webos_profile_stop))\n    {\n        SDL_Delay(2000);\n        if (SDL_AtomicGet(&webos_profile_stop)) break;\n        const Uint32 now = SDL_GetTicks();\n        const Uint32 age = now - (Uint32)SDL_AtomicGet(&webos_last_frame);\n        const int phase = SDL_AtomicGet(&webos_phase);\n        if (age >= 2500 && phase >= WP_BETWEEN && phase <= WP_RESET)\n            fprintf(stderr, \"[webOS perf] no completed frame for %u ms; phase=%s (%u ms)\\n\",\n                    (unsigned)age, webos_phase_names[phase],\n                    (unsigned)(now - (Uint32)SDL_AtomicGet(&webos_phase_since)));\n    }\n    return 0;\n}\nstatic void webos_profile_start()\n{\n    if (webos_profile_started) return;\n    webos_profile_started = true;\n    SDL_AtomicSet(&webos_last_frame, (int)SDL_GetTicks());\n    SDL_AtomicSet(&webos_phase_since, (int)SDL_GetTicks());\n    webos_sample_start = SDL_GetPerformanceCounter();\n    webos_event_ticks = 0;\n    atexit([] { SDL_AtomicSet(&webos_profile_stop, 1); });\n    SDL_Thread *thread = SDL_CreateThread(webos_profile_watchdog, \"eduke-perf\", nullptr);\n    if (thread) SDL_DetachThread(thread);\n}\nstruct WebosPhaseScope\n{\n    const int old;\n    const uint64_t start;\n    uint64_t *const total;\n    uint64_t *const maximum;\n    WebosPhaseScope(WebosPhase phase, uint64_t *sum = nullptr, uint64_t *max = nullptr)\n        : old(SDL_AtomicGet(&webos_phase)), start(SDL_GetPerformanceCounter()), total(sum), maximum(max)\n    {\n        SDL_AtomicSet(&webos_phase_since, (int)SDL_GetTicks());\n        SDL_AtomicSet(&webos_phase, phase);\n    }\n    ~WebosPhaseScope()\n    {\n        const uint64_t elapsed = SDL_GetPerformanceCounter() - start;\n        if (total) *total += elapsed;\n        if (maximum && elapsed > *maximum) *maximum = elapsed;\n        SDL_AtomicSet(&webos_phase_since, (int)SDL_GetTicks());\n        SDL_AtomicSet(&webos_phase, old);\n    }\n};\nstatic void webos_frame_done(uint64_t begin, int actual_vsync, int finish)\n{\n    const uint64_t now = SDL_GetPerformanceCounter();\n    const uint64_t freq = SDL_GetPerformanceFrequency();\n    webos_present_ticks += now - begin;\n    if (webos_last_present && now - webos_last_present > webos_frame_max)\n        webos_frame_max = now - webos_last_present;\n    webos_last_present = now;\n    SDL_AtomicSet(&webos_last_frame, (int)SDL_GetTicks());\n    ++webos_frames;\n    const uint64_t window = now - webos_sample_start;\n    if (window < freq * 2 || !webos_frames) return;\n    const double ms = 1000.0 / (double)freq;\n    const double average = ms / webos_frames;\n    fprintf(stderr, \"[webOS perf] fps=%.1f frame_max=%.1fms present=%.1fms swap=%.1fms swap_max=%.1fms finish=%.1fms events=%.1fms vsync=%d glfinish=%d\\n\",\n            (double)webos_frames * freq / window, webos_frame_max * ms,\n            webos_present_ticks * average, webos_swap_ticks * average,\n            webos_swap_max * ms, webos_finish_ticks * average, webos_event_ticks * average,\n            actual_vsync, finish);\n    webos_sample_start = now;\n    webos_frames = 0;\n    webos_present_ticks = webos_swap_ticks = webos_finish_ticks = webos_event_ticks = 0;\n    webos_swap_max = webos_frame_max = 0;\n}\n\nvoid videoShowFrame(int32_t w)\n{"
  ],
  [
    "    if (!nogl)\n    {\n        if (bpp > 8)\n        {\n            if (palfadedelta)",
    "    if (!nogl)\n    {\n        webos_profile_start();\n        const uint64_t webos_present_begin = SDL_GetPerformanceCounter();\n        WebosPhaseScope webos_present(WP_PRESENT);\n        if (bpp > 8)\n        {\n            if (palfadedelta)"
  ],
  [
    "            ImGui::Render();\n            ImGui_ImplOpenGL3_RenderDrawData",
    "            WebosPhaseScope webos_imgui(WP_IMGUI);\n            ImGui::Render();\n            ImGui_ImplOpenGL3_RenderDrawData"
  ],
  [
    "            MICROPROFILE_SCOPEI(\"Engine\", \"glFinish\", MP_GREEN);\n            glFinish();",
    "            MICROPROFILE_SCOPEI(\"Engine\", \"glFinish\", MP_GREEN);\n            WebosPhaseScope webos_finish(WP_FINISH, &webos_finish_ticks);\n            glFinish();"
  ],
  [
    "            SDL_GL_SwapWindow(sdl_window);",
    "            WebosPhaseScope webos_swap(WP_SWAP, &webos_swap_ticks, &webos_swap_max);\n            SDL_GL_SwapWindow(sdl_window);"
  ],
  [
    "            MICROPROFILE_SCOPEI(\"Engine\", \"glFinish2\", MP_GREEN4);\n            glFinish();",
    "            MICROPROFILE_SCOPEI(\"Engine\", \"glFinish2\", MP_GREEN4);\n            WebosPhaseScope webos_finish(WP_FINISH, &webos_finish_ticks);\n            glFinish();"
  ],
  [
    "        if (w != -1)\n        {\n            if (bpp > 8)\n                polymost_resetState();\n            else\n                glsurface_refresh();\n        }\n\n        return;",
    "        if (w != -1)\n        {\n            WebosPhaseScope webos_reset(WP_RESET);\n            if (bpp > 8)\n                polymost_resetState();\n            else\n                glsurface_refresh();\n        }\n        webos_frame_done(webos_present_begin, vsync_renderlayer, r_glfinish);\n\n        return;"
  ],
  [
    "int32_t handleevents(void)\n{\n    int32_t rv;",
    "int32_t handleevents(void)\n{\n    WebosPhaseScope webos_events(WP_EVENTS, &webos_event_ticks);\n    int32_t rv;"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 profiling patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Break down frame time outside SDL present. Draw counts are nested within rooms/HUD.
(root / "source/build/include/webos_perf.h").write_text("#pragma once\n#include <stdint.h>\nenum WebosDetail { WD_ROOMS, WD_HUD, WD_MOVE, WD_BACKGROUND, WD_SOUND, WD_DRAW, WD_COUNT };\nuint64_t webos_detail_begin(int bucket);\nvoid webos_detail_end(int bucket, uint64_t start);\nstruct WebosDetailScope\n{\n    const int bucket;\n    const uint64_t start;\n    explicit WebosDetailScope(int b) : bucket(b), start(webos_detail_begin(b)) {}\n    ~WebosDetailScope() { webos_detail_end(bucket, start); }\n};\n")
for filename, rules in [
  [
    "source/duke3d/src/game.cpp",
    [
      [
        "void G_DrawRooms(int32_t playerNum, int32_t smoothRatio)\n{",
        "void G_DrawRooms(int32_t playerNum, int32_t smoothRatio)\n{\n    WebosDetailScope webos_rooms(WD_ROOMS);"
      ],
      [
        "int G_DoMoveThings(void)\n{",
        "int G_DoMoveThings(void)\n{\n    WebosDetailScope webos_move(WD_MOVE);"
      ],
      [
        "    G_DrawRooms(screenpeek, smoothratio);\n\n    if (videoGetRenderMode() >= REND_POLYMOST)\n        G_DrawBackground();",
        "    G_DrawRooms(screenpeek, smoothratio);\n\n    if (videoGetRenderMode() >= REND_POLYMOST) {\n        WebosDetailScope webos_background(WD_BACKGROUND);\n        G_DrawBackground();\n    }"
      ]
    ]
  ],
  [
    "source/duke3d/src/screens.cpp",
    [
      [
        "void G_DisplayRest(int32_t smoothratio)\n{",
        "void G_DisplayRest(int32_t smoothratio)\n{\n    WebosDetailScope webos_hud(WD_HUD);"
      ]
    ]
  ],
  [
    "source/duke3d/src/sounds.cpp",
    [
      [
        "void S_Update(void)\n{",
        "void S_Update(void)\n{\n    WebosDetailScope webos_sound(WD_SOUND);"
      ]
    ]
  ],
  [
    "source/build/src/polymost.cpp",
    [
      [
        "void polymost_finishBufferedDrawing(int mode)\n{",
        "void polymost_finishBufferedDrawing(int mode)\n{\n    WebosDetailScope webos_draw(WD_DRAW);"
      ]
    ]
  ]
]:
    p = root / filename
    text = p.read_text()
    # Header is independent of engine types and may be included before upstream headers.
    text = '#include "webos_perf.h"\n' + text
    for old, new in rules:
        if text.count(old) != 1:
            raise SystemExit("EDuke32 detailed profile anchor mismatch: " + old[:100])
        text = text.replace(old, new, 1)
    p.write_text(text)
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
for old, new in [
  [
    "enum WebosPhase { WP_BETWEEN, WP_PRESENT, WP_EVENTS, WP_IMGUI, WP_FINISH, WP_SWAP, WP_RESET };",
    "#include \"webos_perf.h\"\nenum WebosPhase { WP_BETWEEN, WP_PRESENT, WP_EVENTS, WP_IMGUI, WP_FINISH, WP_SWAP, WP_RESET, WP_ROOMS, WP_HUD, WP_MOVE, WP_BACKGROUND, WP_SOUND };"
  ],
  [
    "\"between frames\", \"present\", \"events\", \"ImGui\", \"glFinish\", \"SDL_GL_SwapWindow\", \"renderer reset\"",
    "\"between frames\", \"present\", \"events\", \"ImGui\", \"glFinish\", \"SDL_GL_SwapWindow\", \"renderer reset\", \"rooms\", \"HUD/menu\", \"game logic\", \"background\", \"sound update\""
  ],
  [
    "phase <= WP_RESET",
    "phase <= WP_SOUND"
  ],
  [
    "static bool webos_profile_started;\n",
    "static bool webos_profile_started;\nstatic uint64_t webos_detail_ticks[WD_COUNT], webos_detail_max[WD_COUNT];\nstatic unsigned webos_detail_count[WD_COUNT];\nuint64_t webos_detail_begin(int bucket)\n{\n    if (!webos_profile_started) return 0;\n    if (bucket != WD_DRAW) {\n        SDL_AtomicSet(&webos_phase_since, (int)SDL_GetTicks());\n        SDL_AtomicSet(&webos_phase, WP_ROOMS + bucket);\n    }\n    return SDL_GetPerformanceCounter();\n}\nvoid webos_detail_end(int bucket, uint64_t start)\n{\n    if (!start) return;\n    const uint64_t elapsed = SDL_GetPerformanceCounter() - start;\n    webos_detail_ticks[bucket] += elapsed;\n    if (elapsed > webos_detail_max[bucket]) webos_detail_max[bucket] = elapsed;\n    ++webos_detail_count[bucket];\n    if (bucket != WD_DRAW) {\n        SDL_AtomicSet(&webos_phase_since, (int)SDL_GetTicks());\n        SDL_AtomicSet(&webos_phase, WP_BETWEEN);\n    }\n}\n"
  ],
  [
    "    webos_sample_start = now;\n    webos_frames = 0;",
    "    fprintf(stderr, \"[webOS detail] rooms=%.1fms hud=%.1fms move=%.1fms background=%.1fms sound=%.1fms poly_draw=%.1fms draw_max=%.1fms draws/frame=%.1f\\n\",\n            webos_detail_ticks[WD_ROOMS] * average, webos_detail_ticks[WD_HUD] * average,\n            webos_detail_ticks[WD_MOVE] * average, webos_detail_ticks[WD_BACKGROUND] * average,\n            webos_detail_ticks[WD_SOUND] * average, webos_detail_ticks[WD_DRAW] * average,\n            webos_detail_max[WD_DRAW] * ms, (double)webos_detail_count[WD_DRAW] / webos_frames);\n    for (int i = 0; i < WD_COUNT; ++i) {\n        webos_detail_ticks[i] = webos_detail_max[i] = 0;\n        webos_detail_count[i] = 0;\n    }\n    webos_sample_start = now;\n    webos_frames = 0;"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 detailed profile SDL anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Capture interrupted ARM PC/LR without an on-device debugger or perf.
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
for old, new in [
  [
    "static int webos_profile_watchdog(void *)\n{",
    "// Sample the ARM main thread only on a stall. The signal handler merely copies\n// registers; symbol and mapping lookup runs in the watchdog, not the handler.\n#include <pthread.h>\n#include <ucontext.h>\nstatic pthread_t webos_main_thread;\nstatic bool webos_sample_enabled;\nstatic uint32_t webos_sample_pc, webos_sample_lr, webos_sample_ready;\nstatic void webos_sample_signal(int, siginfo_t *, void *context)\n{\n    const ucontext_t *uc = static_cast<const ucontext_t *>(context);\n    __atomic_store_n(&webos_sample_pc, (uint32_t)uc->uc_mcontext.arm_pc, __ATOMIC_RELAXED);\n    __atomic_store_n(&webos_sample_lr, (uint32_t)uc->uc_mcontext.arm_lr, __ATOMIC_RELAXED);\n    __atomic_store_n(&webos_sample_ready, 1u, __ATOMIC_RELEASE);\n}\nstatic void webos_sample_setup()\n{\n    webos_main_thread = pthread_self();\n    struct sigaction action = {};\n    action.sa_sigaction = webos_sample_signal;\n    action.sa_flags = SA_SIGINFO | SA_RESTART;\n    sigemptyset(&action.sa_mask);\n    if (sigaction(SIGUSR2, &action, nullptr) == 0) {\n        sigset_t signals;\n        sigemptyset(&signals);\n        sigaddset(&signals, SIGUSR2);\n        webos_sample_enabled = pthread_sigmask(SIG_UNBLOCK, &signals, nullptr) == 0;\n    }\n}\nstatic void webos_sample_address(const char *reg, uint32_t address)\n{\n    const uintptr_t pc = (uintptr_t)(address & ~1u);\n    // /proc/self/maps also works for stripped executables and does not require\n    // acquiring the dynamic loader lock from a stalled process.\n    FILE *maps = fopen(\"/proc/self/maps\", \"r\");\n    char line[1024];\n    if (maps) {\n        while (fgets(line, sizeof(line), maps)) {\n            unsigned long start, end, offset;\n            if (sscanf(line, \"%lx-%lx %*4s %lx\", &start, &end, &offset) == 3 &&\n                pc >= start && pc < end) {\n                fprintf(stderr, \"[webOS sample] %s=0x%08x file_offset=0x%lx map=%s\",\n                        reg, (unsigned)address, (unsigned long)(pc - start + offset), line);\n                fclose(maps);\n                return;\n            }\n        }\n        fclose(maps);\n    }\n    fprintf(stderr, \"[webOS sample] %s=0x%08x mapping unavailable\\n\", reg, (unsigned)address);\n}\nstatic void webos_sample_stall()\n{\n    if (!webos_sample_enabled) return;\n    __atomic_store_n(&webos_sample_ready, 0u, __ATOMIC_RELEASE);\n    if (pthread_kill(webos_main_thread, SIGUSR2) != 0) return;\n    for (int i = 0; i < 10 && !__atomic_load_n(&webos_sample_ready, __ATOMIC_ACQUIRE); ++i)\n        SDL_Delay(5);\n    if (__atomic_load_n(&webos_sample_ready, __ATOMIC_ACQUIRE)) {\n        webos_sample_address(\"pc\", __atomic_load_n(&webos_sample_pc, __ATOMIC_RELAXED));\n        webos_sample_address(\"lr\", __atomic_load_n(&webos_sample_lr, __ATOMIC_RELAXED));\n    } else {\n        fprintf(stderr, \"[webOS sample] main thread did not respond to sample signal\\n\");\n    }\n}\n\nstatic int webos_profile_watchdog(void *)\n{"
  ],
  [
    "        if (age >= 2500 && phase >= WP_BETWEEN && phase <= WP_SOUND)\n            fprintf(stderr, \"[webOS perf] no completed frame for %u ms; phase=%s (%u ms)\\n\",\n                    (unsigned)age, webos_phase_names[phase],\n                    (unsigned)(now - (Uint32)SDL_AtomicGet(&webos_phase_since)));",
    "        if (age >= 2500 && phase >= WP_BETWEEN && phase <= WP_SOUND) {\n            fprintf(stderr, \"[webOS perf] no completed frame for %u ms; phase=%s (%u ms)\\n\",\n                    (unsigned)age, webos_phase_names[phase],\n                    (unsigned)(now - (Uint32)SDL_AtomicGet(&webos_phase_since)));\n            webos_sample_stall();\n        }"
  ],
  [
    "    SDL_Thread *thread = SDL_CreateThread(webos_profile_watchdog, \"eduke-perf\", nullptr);",
    "    webos_sample_setup();\n    SDL_Thread *thread = SDL_CreateThread(webos_profile_watchdog, \"eduke-perf\", nullptr);"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 sample patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Guard the frame limiter against zero intervals, clock rollback and large gaps.
for path, old, new in [
  [
    "source/build/src/baselayer.cpp",
    "    if (g_frameDelay != lastDelay)\n        lastFrameTicks = timerGetNanoTicks(), lastDelay = g_frameDelay;\n\n    uint64_t frameTicks = timerGetNanoTicks();\n\n    if (frameTicks - lastFrameTicks >= g_frameDelay)\n    {\n        do\n            lastFrameTicks += g_frameDelay;\n        while (frameTicks - lastFrameTicks >= g_frameDelay);\n\n        return true;\n    }",
    "    const uint64_t frameTicks = timerGetNanoTicks();\n\n    // A zero tick interval cannot make progress in the old catch-up loop.\n    // Permit rendering while the timer is unavailable.\n    static bool warnedZeroDelay;\n    if (g_frameDelay == 0)\n    {\n        if (!warnedZeroDelay)\n            fprintf(stderr, \"[webOS timing] zero frame interval: fps=%d refresh=%.2f tickrate=%llu\\n\",\n                    r_maxfps, refreshfreq, (unsigned long long)timerGetNanoTickRate());\n        warnedZeroDelay = true;\n        lastFrameTicks = frameTicks;\n        lastDelay = 0;\n        return true;\n    }\n    warnedZeroDelay = false;\n\n    if (g_frameDelay != lastDelay)\n    {\n        lastFrameTicks = frameTicks;\n        lastDelay = g_frameDelay;\n        return false;\n    }\n\n    // The timer may be rebased (e.g. on level entry). Never subtract a\n    // newer unsigned timestamp from an older one.\n    if (frameTicks < lastFrameTicks)\n    {\n        fprintf(stderr, \"[webOS timing] clock moved backwards: now=%llu previous=%llu interval=%llu\\n\",\n                (unsigned long long)frameTicks, (unsigned long long)lastFrameTicks,\n                (unsigned long long)g_frameDelay);\n        lastFrameTicks = frameTicks;\n        return true;\n    }\n\n    const uint64_t elapsed = frameTicks - lastFrameTicks;\n    if (elapsed >= g_frameDelay)\n    {\n        if (elapsed / g_frameDelay > 120)\n            fprintf(stderr, \"[webOS timing] large frame gap: elapsed=%llu interval=%llu\\n\",\n                    (unsigned long long)elapsed, (unsigned long long)g_frameDelay);\n\n        // Equivalent to advancing whole frame intervals, but bounded work\n        // regardless of the duration of a pause or the number of missed frames.\n        lastFrameTicks = frameTicks - elapsed % g_frameDelay;\n        return true;\n    }"
  ],
  [
    "source/build/include/baselayer.h",
    "        case -1: maxFPS = refreshfreq; break;",
    "        case -1: maxFPS = (refreshfreq >= 1.0 && refreshfreq <= 1000.0) ? (int)refreshfreq : 60; break;"
  ],
  [
    "source/build/include/baselayer.h",
    "    return tabledivide64(timerGetNanoTickRate(), maxFPS);",
    "    if (maxFPS <= 0) return 0;\n    return timerGetNanoTickRate() / (uint64_t)maxFPS;"
  ],
  [
    "source/build/src/sdlayer.cpp",
    "    static double lastrefreshfreq;",
    "    // Some Wayland backends cannot report refresh rate (0 Hz).\n    if (!(refreshfreq >= 1.0 && refreshfreq <= 1000.0))\n    {\n        fprintf(stderr, \"[webOS timing] invalid display refresh %.2f Hz; using 60 Hz\\n\", refreshfreq);\n        refreshfreq = 60.0;\n    }\n\n    static double lastrefreshfreq;"
  ]
]:
    p = root / path
    text = p.read_text()
    if text.count(old) != 1:
        raise SystemExit("EDuke32 frame timing anchor mismatch: " + path + ": " + old[:100])
    p.write_text(text.replace(old, new, 1))

# CPU profile while gameplay is progressing, not just during a stall.
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
old, new = ["static int webos_profile_watchdog(void *)\n{\n    while (!SDL_AtomicGet(&webos_profile_stop))\n    {\n        SDL_Delay(2000);\n        if (SDL_AtomicGet(&webos_profile_stop)) break;\n        const Uint32 now = SDL_GetTicks();\n        const Uint32 age = now - (Uint32)SDL_AtomicGet(&webos_last_frame);\n        const int phase = SDL_AtomicGet(&webos_phase);\n        if (age >= 2500 && phase >= WP_BETWEEN && phase <= WP_SOUND) {\n            fprintf(stderr, \"[webOS perf] no completed frame for %u ms; phase=%s (%u ms)\\n\",\n                    (unsigned)age, webos_phase_names[phase],\n                    (unsigned)(now - (Uint32)SDL_AtomicGet(&webos_phase_since)));\n            webos_sample_stall();\n        }\n    }\n    return 0;\n}","// Statistical main-thread profiler. Sample at jittered intervals to avoid\n// synchronizing with recurring game/render ticks. Keep logging off the main\n// thread and batch captures to limit overhead and retain exact PCs and LRs.\nstruct WebosHotSample { uint32_t pc, lr; };\nstatic bool webos_capture_hot(WebosHotSample &sample)\n{\n    if (!webos_sample_enabled) return false;\n    __atomic_store_n(&webos_sample_ready, 0u, __ATOMIC_RELEASE);\n    if (pthread_kill(webos_main_thread, SIGUSR2) != 0) return false;\n    for (int i = 0; i < 5 && !__atomic_load_n(&webos_sample_ready, __ATOMIC_ACQUIRE); ++i)\n        SDL_Delay(1);\n    if (!__atomic_load_n(&webos_sample_ready, __ATOMIC_ACQUIRE)) return false;\n    sample.pc = __atomic_load_n(&webos_sample_pc, __ATOMIC_RELAXED);\n    sample.lr = __atomic_load_n(&webos_sample_lr, __ATOMIC_RELAXED);\n    return true;\n}\nstatic void webos_hot_report(const WebosHotSample *samples, unsigned count, unsigned missed, Uint32 span)\n{\n    if (!count) return;\n    fprintf(stderr, \"[webOS hot] samples=%u missed=%u span=%ums (pc:lr in hex)\\n\",\n            count, missed, (unsigned)span);\n    for (unsigned i = 0; i < count; ) {\n        char line[512];\n        unsigned used = 0;\n        for (unsigned j = 0; j < 20 && i < count; ++i, ++j)\n            used += snprintf(line + used, sizeof(line) - used, \" %08x:%08x\",\n                             (unsigned)samples[i].pc, (unsigned)samples[i].lr);\n        fprintf(stderr, \"[webOS hot] pcs%s\\n\", line);\n    }\n    FILE *maps = fopen(\"/proc/self/maps\", \"r\");\n    if (maps) {\n        char line[1024];\n        while (fgets(line, sizeof(line), maps)) {\n            unsigned long start, end, offset;\n            if (sscanf(line, \"%lx-%lx %*4s %lx\", &start, &end, &offset) != 3) continue;\n            for (unsigned i = 0; i < count; ++i) {\n                unsigned long pc = samples[i].pc & ~1u, lr = samples[i].lr & ~1u;\n                if ((pc >= start && pc < end) || (lr >= start && lr < end)) {\n                    fprintf(stderr, \"[webOS hot] map=%s\", line);\n                    break;\n                }\n            }\n        }\n        fclose(maps);\n    }\n}\nstatic int webos_profile_watchdog(void *)\n{\n    WebosHotSample samples[256];\n    unsigned count = 0, missed = 0;\n    Uint32 reportStart = SDL_GetTicks(), lastStall = reportStart;\n    uint32_t jitter = 0x8bc72e53u;\n    while (!SDL_AtomicGet(&webos_profile_stop))\n    {\n        jitter = jitter * 1664525u + 1013904223u;\n        SDL_Delay(19 + (jitter >> 24) % 13);\n        if (SDL_AtomicGet(&webos_profile_stop)) break;\n        const Uint32 now = SDL_GetTicks();\n        const Uint32 age = now - (Uint32)SDL_AtomicGet(&webos_last_frame);\n        const int phase = SDL_AtomicGet(&webos_phase);\n        if (age >= 2500 && phase >= WP_BETWEEN && phase <= WP_SOUND) {\n            if (now - lastStall >= 2000) {\n                lastStall = now;\n                fprintf(stderr, \"[webOS perf] no completed frame for %u ms; phase=%s (%u ms)\\n\",\n                        (unsigned)age, webos_phase_names[phase],\n                        (unsigned)(now - (Uint32)SDL_AtomicGet(&webos_phase_since)));\n                webos_sample_stall();\n            }\n        } else if (count < sizeof(samples) / sizeof(samples[0])) {\n            if (webos_capture_hot(samples[count])) ++count;\n            else ++missed;\n        }\n        if (now - reportStart >= 3000 || count == sizeof(samples) / sizeof(samples[0])) {\n            webos_hot_report(samples, count, missed, now - reportStart);\n            reportStart = now;\n            count = missed = 0;\n        }\n    }\n    return 0;\n}"]
if text.count(old) != 1:
    raise SystemExit("EDuke32 statistical profiler anchor mismatch")
p.write_text(text.replace(old, new, 1))
