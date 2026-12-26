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


# Trace blocking poll calls from the main thread without high-frequency sampling.
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
for old, new in [
  [
    "static pthread_t webos_main_thread;",
    "extern \"C\" void webos_poll_profile_start(void);\nstatic pthread_t webos_main_thread;"
  ],
  [
    "    webos_sample_setup();\n    SDL_Thread *thread",
    "    webos_poll_profile_start();\n    webos_sample_setup();\n    SDL_Thread *thread"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 poll trace anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Attribute Wayland polling time to its exact GL entry point.
p = root / "source/build/src/sdlayer.cpp"
text = p.read_text()
for old, new in [
  [
    "static void* PosixGetProcAddressMobile (const char * name)",
    "// Tag blocking calls with the exact OpenGL entry point, including calls\n// made via GLAD pointers resolved from GL4ES (not via ELF interposition).\nextern \"C\" const char *webos_gl_trace_enter(const char *);\nextern \"C\" void webos_gl_trace_leave(const char *);\nstruct WebosGLTraceScope {\n    const char *old;\n    explicit WebosGLTraceScope(const char *name) : old(webos_gl_trace_enter(name)) {}\n    ~WebosGLTraceScope() { webos_gl_trace_leave(old); }\n};\ntemplate <typename F, F *Slot> struct WebosGLTrace;\ntemplate <typename R, typename... Args, R (**Slot)(Args...)>\nstruct WebosGLTrace<R (*)(Args...), Slot> {\n    using F = R (*)(Args...);\n    static F &original() { static F fn = nullptr; return fn; }\n    static const char *&label() { static const char *name = nullptr; return name; }\n    static R call(Args... args) {\n        WebosGLTraceScope scope(label());\n        return original()(args...);\n    }\n    static void install(const char *name) {\n        if (*Slot && *Slot != &call) {\n            original() = *Slot;\n            label() = name;\n            *Slot = &call;\n        }\n    }\n};\nstatic void webos_install_gl_trace()\n{\n#define WEBOS_GL_TRACE(name) WebosGLTrace<decltype(glad_##name), &glad_##name>::install(#name)\n    WEBOS_GL_TRACE(glActiveTexture);\n    WEBOS_GL_TRACE(glAlphaFunc);\n    WEBOS_GL_TRACE(glAttachShader);\n    WEBOS_GL_TRACE(glBegin);\n    WEBOS_GL_TRACE(glBeginQuery);\n    WEBOS_GL_TRACE(glBindAttribLocation);\n    WEBOS_GL_TRACE(glBindBuffer);\n    WEBOS_GL_TRACE(glBindFramebufferEXT);\n    WEBOS_GL_TRACE(glBindSampler);\n    WEBOS_GL_TRACE(glBindTexture);\n    WEBOS_GL_TRACE(glBlendEquation);\n    WEBOS_GL_TRACE(glBlendFunc);\n    WEBOS_GL_TRACE(glBufferData);\n    WEBOS_GL_TRACE(glBufferStorage);\n    WEBOS_GL_TRACE(glBufferSubData);\n    WEBOS_GL_TRACE(glCheckFramebufferStatusEXT);\n    WEBOS_GL_TRACE(glClear);\n    WEBOS_GL_TRACE(glClearColor);\n    WEBOS_GL_TRACE(glClearStencil);\n    WEBOS_GL_TRACE(glClientActiveTexture);\n    WEBOS_GL_TRACE(glClientWaitSync);\n    WEBOS_GL_TRACE(glClipPlane);\n    WEBOS_GL_TRACE(glColor3f);\n    WEBOS_GL_TRACE(glColor4f);\n    WEBOS_GL_TRACE(glColor4ub);\n    WEBOS_GL_TRACE(glColorMask);\n    WEBOS_GL_TRACE(glCompileShader);\n    WEBOS_GL_TRACE(glCompressedTexImage2D);\n    WEBOS_GL_TRACE(glCreateProgram);\n    WEBOS_GL_TRACE(glCreateShader);\n    WEBOS_GL_TRACE(glCullFace);\n    WEBOS_GL_TRACE(glDeleteBuffers);\n    WEBOS_GL_TRACE(glDeleteFramebuffersEXT);\n    WEBOS_GL_TRACE(glDeleteProgram);\n    WEBOS_GL_TRACE(glDeleteQueries);\n    WEBOS_GL_TRACE(glDeleteShader);\n    WEBOS_GL_TRACE(glDeleteSync);\n    WEBOS_GL_TRACE(glDeleteTextures);\n    WEBOS_GL_TRACE(glDepthFunc);\n    WEBOS_GL_TRACE(glDepthMask);\n    WEBOS_GL_TRACE(glDepthRange);\n    WEBOS_GL_TRACE(glDetachShader);\n    WEBOS_GL_TRACE(glDisable);\n    WEBOS_GL_TRACE(glDisableClientState);\n    WEBOS_GL_TRACE(glDisableVertexAttribArray);\n    WEBOS_GL_TRACE(glDrawArrays);\n    WEBOS_GL_TRACE(glDrawBuffer);\n    WEBOS_GL_TRACE(glDrawElements);\n    WEBOS_GL_TRACE(glEnable);\n    WEBOS_GL_TRACE(glEnableClientState);\n    WEBOS_GL_TRACE(glEnableVertexAttribArray);\n    WEBOS_GL_TRACE(glEnd);\n    WEBOS_GL_TRACE(glEndQuery);\n    WEBOS_GL_TRACE(glFenceSync);\n    WEBOS_GL_TRACE(glFinish);\n    WEBOS_GL_TRACE(glFogf);\n    WEBOS_GL_TRACE(glFogfv);\n    WEBOS_GL_TRACE(glFogi);\n    WEBOS_GL_TRACE(glFramebufferTexture2DEXT);\n    WEBOS_GL_TRACE(glFrontFace);\n    WEBOS_GL_TRACE(glGenBuffers);\n    WEBOS_GL_TRACE(glGenFramebuffersEXT);\n    WEBOS_GL_TRACE(glGenQueries);\n    WEBOS_GL_TRACE(glGenSamplers);\n    WEBOS_GL_TRACE(glGenTextures);\n    WEBOS_GL_TRACE(glGetAttribLocation);\n    WEBOS_GL_TRACE(glGetCompressedTexImage);\n    WEBOS_GL_TRACE(glGetError);\n    WEBOS_GL_TRACE(glGetFloatv);\n    WEBOS_GL_TRACE(glGetIntegerv);\n    WEBOS_GL_TRACE(glGetProgramInfoLog);\n    WEBOS_GL_TRACE(glGetProgramiv);\n    WEBOS_GL_TRACE(glGetQueryObjectiv);\n    WEBOS_GL_TRACE(glGetShaderInfoLog);\n    WEBOS_GL_TRACE(glGetShaderSource);\n    WEBOS_GL_TRACE(glGetShaderiv);\n    WEBOS_GL_TRACE(glGetString);\n    WEBOS_GL_TRACE(glGetTexLevelParameteriv);\n    WEBOS_GL_TRACE(glGetUniformLocation);\n    WEBOS_GL_TRACE(glHint);\n    WEBOS_GL_TRACE(glIsBuffer);\n    WEBOS_GL_TRACE(glIsEnabled);\n    WEBOS_GL_TRACE(glIsProgram);\n    WEBOS_GL_TRACE(glIsSampler);\n    WEBOS_GL_TRACE(glIsSync);\n    WEBOS_GL_TRACE(glIsTexture);\n    WEBOS_GL_TRACE(glLightfv);\n    WEBOS_GL_TRACE(glLinkProgram);\n    WEBOS_GL_TRACE(glLoadIdentity);\n    WEBOS_GL_TRACE(glLoadMatrixf);\n    WEBOS_GL_TRACE(glMapBuffer);\n    WEBOS_GL_TRACE(glMapBufferRange);\n    WEBOS_GL_TRACE(glMatrixMode);\n    WEBOS_GL_TRACE(glMultMatrixf);\n    WEBOS_GL_TRACE(glMultiTexCoord2f);\n    WEBOS_GL_TRACE(glNormal3f);\n    WEBOS_GL_TRACE(glNormalPointer);\n    WEBOS_GL_TRACE(glOrtho);\n    WEBOS_GL_TRACE(glPixelStorei);\n    WEBOS_GL_TRACE(glPolygonMode);\n    WEBOS_GL_TRACE(glPolygonOffset);\n    WEBOS_GL_TRACE(glPopAttrib);\n    WEBOS_GL_TRACE(glPopMatrix);\n    WEBOS_GL_TRACE(glPushAttrib);\n    WEBOS_GL_TRACE(glPushMatrix);\n    WEBOS_GL_TRACE(glReadBuffer);\n    WEBOS_GL_TRACE(glReadPixels);\n    WEBOS_GL_TRACE(glRecti);\n    WEBOS_GL_TRACE(glRotatef);\n    WEBOS_GL_TRACE(glSamplerParameterf);\n    WEBOS_GL_TRACE(glSamplerParameteri);\n    WEBOS_GL_TRACE(glScalef);\n    WEBOS_GL_TRACE(glScissor);\n    WEBOS_GL_TRACE(glShadeModel);\n    WEBOS_GL_TRACE(glShaderSource);\n    WEBOS_GL_TRACE(glStencilFunc);\n    WEBOS_GL_TRACE(glStencilOp);\n    WEBOS_GL_TRACE(glTexCoord2f);\n    WEBOS_GL_TRACE(glTexCoordPointer);\n    WEBOS_GL_TRACE(glTexEnvf);\n    WEBOS_GL_TRACE(glTexImage2D);\n    WEBOS_GL_TRACE(glTexImage3D);\n    WEBOS_GL_TRACE(glTexParameterf);\n    WEBOS_GL_TRACE(glTexParameteri);\n    WEBOS_GL_TRACE(glTexSubImage2D);\n    WEBOS_GL_TRACE(glTranslatef);\n    WEBOS_GL_TRACE(glUniform1f);\n    WEBOS_GL_TRACE(glUniform1i);\n    WEBOS_GL_TRACE(glUniform2f);\n    WEBOS_GL_TRACE(glUniform2fv);\n    WEBOS_GL_TRACE(glUniform3fv);\n    WEBOS_GL_TRACE(glUniform4f);\n    WEBOS_GL_TRACE(glUniform4fv);\n    WEBOS_GL_TRACE(glUniformMatrix4fv);\n    WEBOS_GL_TRACE(glUnmapBuffer);\n    WEBOS_GL_TRACE(glUseProgram);\n    WEBOS_GL_TRACE(glVertex2f);\n    WEBOS_GL_TRACE(glVertex2i);\n    WEBOS_GL_TRACE(glVertex3f);\n    WEBOS_GL_TRACE(glVertex3fv);\n    WEBOS_GL_TRACE(glVertexAttrib3fv);\n    WEBOS_GL_TRACE(glVertexAttribPointer);\n    WEBOS_GL_TRACE(glVertexPointer);\n    WEBOS_GL_TRACE(glViewport);\n#undef WEBOS_GL_TRACE\n}\n\nstatic void* PosixGetProcAddressMobile (const char * name)"
  ],
  [
    "        if (!nogl && !gladLoadGLLoader(PosixGetProcAddressMobile)) nogl = 1;",
    "        if (!nogl && !gladLoadGLLoader(PosixGetProcAddressMobile)) nogl = 1;\n        if (!nogl) webos_install_gl_trace();"
  ],
  [
    "            SDL_GL_SwapWindow(sdl_window);",
    "            WebosGLTraceScope webos_glswap(\"SDL_GL_SwapWindow\");\n            SDL_GL_SwapWindow(sdl_window);"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("EDuke32 GL trace anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)

# Cheaper per-pixel work for the single-core Mali GPU, still at 1080p: skip
# unused shader features and sample one shade row instead of blending two.
# r_shadeinterpolate can be turned back on in the console.
p = root / "source/build/src/polymost1Frag.glsl"
old_shader = p.read_text()
new_shader = (Path(__file__).resolve().parent.parent / "src/eduke-polymost1Frag.glsl").read_text()
def shader_uniforms(source):
    return sorted(line.strip() for line in source.splitlines() if line.startswith("uniform "))
if new_shader != old_shader:
    if "transitionBlend" not in old_shader or shader_uniforms(old_shader) != shader_uniforms(new_shader):
        raise SystemExit("EDuke32 fragment shader does not match the webOS replacement")
    p.write_text(new_shader)
p = root / "source/build/src/polymost.cpp"
text = p.read_text()
old = "int32_t r_shadeinterpolate = 1;"
if text.count(old) != 1:
    raise SystemExit("EDuke32 shade interpolation anchor mismatch")
p.write_text(text.replace(old, "int32_t r_shadeinterpolate = 0;", 1))

def patch_once(path, rules):
    p = root / path
    text = p.read_text()
    for old, new in rules:
        if text.count(old) != 1:
            raise SystemExit("EDuke32 patch anchor mismatch: " + path + ": " + old[:100])
        text = text.replace(old, new, 1)
    p.write_text(text)

# Third Polymost program with every optional feature compiled out. Leave it as
# soon as a feature is switched on; return to it at the next eligible draw.
leave = "    webos_selectProgram(false);\n"
rules = [
  ["static GLuint polymost1ExtendedShaderProgramID = 0;",
   "static GLuint polymost1ExtendedShaderProgramID = 0;\nstatic GLuint webosFastShaderProgramID = 0;"],
  ["void polymost_setColorCorrection(vec4f_t const &colorCorrection)\n{",
   """static void webos_selectProgram(bool allowFast)
{
    if (!webosFastShaderProgramID || !gl.currentShaderProgramID || gl.currentShaderProgramID != polymost1CurrentShaderProgramID)
        return;

    bool const extended = polymost1UseDetailMapping != 0.f || polymost1UseGlowMapping != 0.f;
    bool const fast = !extended && polymost1UsePalette == 1.f && polymost1UseColorOnly == 0.f
                   && polymost1NPOTEmulation.z == 0.f && polymost1ShadeInterpolate == 0.f
                   && g_glColorCorrection.x == 1.f && g_glColorCorrection.y == 1.f && g_glColorCorrection.z == 1.f;

    if (fast)
    {
        if (allowFast && polymost1CurrentShaderProgramID != webosFastShaderProgramID)
            polymost_setCurrentShaderProgram(webosFastShaderProgramID);
    }
    else if (polymost1CurrentShaderProgramID == webosFastShaderProgramID)
        polymost_setCurrentShaderProgram(extended ? polymost1ExtendedShaderProgramID : polymost1BasicShaderProgramID);
}

void polymost_setColorCorrection(vec4f_t const &colorCorrection)
{"""],
  ["    glUniform1f(polymost1UseColorOnlyLoc, polymost1UseColorOnly);\n}\n\nvoid polymost_usePaletteIndexing",
   "    glUniform1f(polymost1UseColorOnlyLoc, polymost1UseColorOnly);\n" + leave + "}\n\nvoid polymost_usePaletteIndexing"],
  ["    glUniform1f(polymost1UsePaletteLoc, polymost1UsePalette);\n}\n\nvoid polymost_useDetailMapping",
   "    glUniform1f(polymost1UsePaletteLoc, polymost1UsePalette);\n" + leave + "}\n\nvoid polymost_useDetailMapping"],
  ["1.f/factor };\n    glUniform4f(polymost1NPOTEmulationLoc, polymost1NPOTEmulation.x, polymost1NPOTEmulation.y, polymost1NPOTEmulation.z, polymost1NPOTEmulation.w);\n",
   "1.f/factor };\n    glUniform4f(polymost1NPOTEmulationLoc, polymost1NPOTEmulation.x, polymost1NPOTEmulation.y, polymost1NPOTEmulation.z, polymost1NPOTEmulation.w);\n" + leave],
  ["    polymost1ShadeInterpolate = shadeInterpolate;\n    glUniform1f(polymost1ShadeInterpolateLoc, polymost1ShadeInterpolate);\n",
   "    polymost1ShadeInterpolate = shadeInterpolate;\n    glUniform1f(polymost1ShadeInterpolateLoc, polymost1ShadeInterpolate);\n" + leave],
  ["void polymost_finishBufferedDrawing(int mode)\n{\n    WebosDetailScope webos_draw(WD_DRAW);",
   "void polymost_finishBufferedDrawing(int mode)\n{\n    WebosDetailScope webos_draw(WD_DRAW);\n    webos_selectProgram(true);"],
  ["        polymost1BasicShaderProgramID = glCreateProgram();\n",
   """        // Same source with WEBOS_FAST in place of the (disabled) extended define.
        if (extDefineSubstr)
        {
            char *fastFrag = (char *)Xmalloc(polymost1BasicFragLen);
            Bmemcpy(fastFrag, polymost1BasicFrag, polymost1BasicFragLen);
            char const fastDefine[] = "#define WEBOS_FAST         ";
            static_assert(sizeof(fastDefine) == sizeof(" #define POLYMOST1_EXTENDED"), "define length");
            Bmemcpy(fastFrag + (extDefineSubstr - polymost1BasicFrag), fastDefine, sizeof(fastDefine) - 1);

            GLuint const fastID = glCreateProgram();
            GLuint const fastFragID = polymost2_compileShader(GL_FRAGMENT_SHADER, fastFrag, polymost1BasicFragLen);
            glAttachShader(fastID, polymost1BasicVertexShaderID);
            glAttachShader(fastID, fastFragID);
            glLinkProgram(fastID);
            GLint linked = 0;
            glGetProgramiv(fastID, GL_LINK_STATUS, &linked);
            glDetachShader(fastID, polymost1BasicVertexShaderID);
            glDetachShader(fastID, fastFragID);
            glDeleteShader(fastFragID);
            Xfree(fastFrag);
            webosFastShaderProgramID = linked ? fastID : 0;
            if (!linked) glDeleteProgram(fastID);
            fprintf(stderr, "[webOS shader] fast program %s\\n", linked ? "ready" : "unavailable, using the basic program");
        }

        polymost1BasicShaderProgramID = glCreateProgram();
"""],
  ["    polymost_setPalswapSize(256, numshades+1);\n    polymost_setCurrentShaderProgram(polymost1BasicShaderProgramID);\n",
   """    polymost_setPalswapSize(256, numshades+1);
    if (webosFastShaderProgramID)
    {
        polymost_setCurrentShaderProgram(webosFastShaderProgramID);
        glUniform1i(polymost1TexSamplerLoc, 0);
        glUniform1i(polymost1PalSwapSamplerLoc, 1);
        glUniform1i(polymost1PaletteSamplerLoc, 2);
    }
    polymost_setCurrentShaderProgram(polymost1BasicShaderProgramID);
"""],
]
patch_once("source/build/src/polymost.cpp", rules)

# Measure pure GPU render time once per report: from the end of the frame's
# first glClear (which waits for a free buffer) to a glFinish before the swap.
patch_once("source/build/src/sdlayer.cpp", [
  ["            WebosGLTraceScope webos_glswap(\"SDL_GL_SwapWindow\");\n",
   """            static uint64_t webos_gpu_last;
            uint64_t const webos_gpu_now = SDL_GetPerformanceCounter();
            if (webos_first_clear && webos_gpu_now - webos_gpu_last >= 2 * SDL_GetPerformanceFrequency())
            {
                webos_gpu_last = webos_gpu_now;
                glad_glFinish();
                double const webos_ms = 1000.0 / SDL_GetPerformanceFrequency();
                fprintf(stderr, "[webOS gpu] submit=%.1fms render_total=%.1fms\\n",
                        (webos_gpu_now - webos_first_clear) * webos_ms,
                        (SDL_GetPerformanceCounter() - webos_first_clear) * webos_ms);
            }
            webos_first_clear = 0;
            WebosGLTraceScope webos_glswap("SDL_GL_SwapWindow");
"""],
  ["template <typename F, F *Slot> struct WebosGLTrace;\n",
   "static uint64_t webos_first_clear;\ntemplate <typename F, F *Slot> struct WebosGLTrace;\n"],
  ["static void webos_install_gl_trace()\n{\n",
   """static PFNGLCLEARPROC webos_traced_clear;
static void APIENTRY webos_clear(GLbitfield mask)
{
    webos_traced_clear(mask);
    if (!webos_first_clear) webos_first_clear = SDL_GetPerformanceCounter();
}
static void webos_install_gl_trace()
{
"""],
  ["        if (!nogl) webos_install_gl_trace();",
   "        if (!nogl) {\n            webos_install_gl_trace();\n            if (glad_glClear != &webos_clear) { webos_traced_clear = glad_glClear; glad_glClear = &webos_clear; }\n        }"],
])

# Controller defaults taken from the JFDuke3D Xbox profile, walking by default.
patch_once("source/duke3d/src/config.cpp", [
  ["    ud.auto_run               = 1;", "    ud.auto_run               = 0;"],
  ["        { CONTROLLER_BUTTON_A, gamefunc_Open },\n        { CONTROLLER_BUTTON_B, gamefunc_Inventory },\n",
   "        { CONTROLLER_BUTTON_A, gamefunc_Jump },\n        { CONTROLLER_BUTTON_B, gamefunc_Center_View },\n"],
  ["        { CONTROLLER_BUTTON_LEFTSTICK, gamefunc_Run },\n        { CONTROLLER_BUTTON_RIGHTSTICK, gamefunc_Toggle_Crouch },\n        { CONTROLLER_BUTTON_DPAD_UP, gamefunc_Previous_Weapon },\n        { CONTROLLER_BUTTON_DPAD_DOWN, gamefunc_Next_Weapon },\n        { CONTROLLER_BUTTON_LEFTSHOULDER, gamefunc_Crouch },\n        { CONTROLLER_BUTTON_RIGHTSHOULDER, gamefunc_Alt_Fire },\n        { CONTROLLER_BUTTON_MISC, gamefunc_Third_Person_View },\n",
   "        { CONTROLLER_BUTTON_LEFTSTICK, gamefunc_AutoRun },\n        { CONTROLLER_BUTTON_RIGHTSTICK, gamefunc_Toggle_Crouch },\n        { CONTROLLER_BUTTON_DPAD_UP, gamefunc_Inventory },\n        { CONTROLLER_BUTTON_DPAD_DOWN, gamefunc_MedKit },\n        { CONTROLLER_BUTTON_LEFTSHOULDER, gamefunc_Previous_Weapon },\n        { CONTROLLER_BUTTON_RIGHTSHOULDER, gamefunc_Next_Weapon },\n"],
  ["        { CONTROLLER_BUTTON_X, gamefunc_Inventory },", "        { CONTROLLER_BUTTON_X, gamefunc_Open },"],
  ["        { CONTROLLER_AXIS_TRIGGERLEFT, 1, gamefunc_Jump },", "        { CONTROLLER_AXIS_TRIGGERLEFT, 1, gamefunc_Run },"],
  # JFDuke3D: look scale 8192 of 65536 is half of this port's default speed.
  ["    CONFIG_SetJoystickAnalogAxisSensitivity(CONTROLLER_AXIS_RIGHTX, DEFAULTJOYSTICKANALOGUESENSITIVITY);\n    CONFIG_SetJoystickAnalogAxisSensitivity(CONTROLLER_AXIS_RIGHTY, DEFAULTJOYSTICKANALOGUESENSITIVITY);\n",
   "    CONFIG_SetJoystickAnalogAxisSensitivity(CONTROLLER_AXIS_RIGHTX, DEFAULTJOYSTICKANALOGUESENSITIVITY * 0.5f);\n    CONFIG_SetJoystickAnalogAxisSensitivity(CONTROLLER_AXIS_RIGHTY, DEFAULTJOYSTICKANALOGUESENSITIVITY * 0.5f);\n    for (int axis = CONTROLLER_AXIS_LEFTX; axis <= CONTROLLER_AXIS_RIGHTY; ++axis)\n        CONFIG_SetJoystickAnalogAxisDeadSaturate(axis, 1250, 9688);\n"],
  ["    ud.config.JoystickAimAssist     = 1;\n    ud.config.JoystickAimWeight     = 4;\n    ud.config.JoystickViewCentering = 4;\n",
   "    // Not present in JFDuke3D; still available in the controller menu.\n    ud.config.JoystickAimAssist     = 0;\n    ud.config.JoystickAimWeight     = 0;\n    ud.config.JoystickViewCentering = 0;\n"],
  # A configuration saved by an older build holds its old default bindings.
  # Ignore those once; bindings saved from now on are kept.
  ["    if (ud.config.scripthandle < 0) return;\n\n    for (i=0; i<MAXJOYBUTTONSANDHATS; i++)\n    {\n        Bsprintf(str,\"ControllerButton%d\",i);",
   "    int32_t preset = 0;\n    if (ud.config.scripthandle >= 0)\n        SCRIPT_GetNumber(ud.config.scripthandle, \"Controls\", \"WebOSControllerPreset\", &preset);\n    webos_controller_preset_old = preset < 1;\n\n    if (ud.config.scripthandle < 0) return;\n\n    if (!webos_controller_preset_old)\n    for (i=0; i<MAXJOYBUTTONSANDHATS; i++)\n    {\n        Bsprintf(str,\"ControllerButton%d\",i);"],
  ["    // map over the axes\n    for (i=0; i<MAXJOYAXES; i++)\n    {\n        Bsprintf(str,\"ControllerAnalogAxes%d\",i);",
   "    // map over the axes\n    if (!webos_controller_preset_old)\n    for (i=0; i<MAXJOYAXES; i++)\n    {\n        Bsprintf(str,\"ControllerAnalogAxes%d\",i);"],
  ["void CONFIG_SetupJoystick(void)\n{", "static bool webos_controller_preset_old;\n\nvoid CONFIG_SetupJoystick(void)\n{"],
  ["    OSD_Exec(tempbuf);\n\n#ifdef __ANDROID__",
   "    OSD_Exec(tempbuf);\n\n    if (webos_controller_preset_old)\n    {\n        ud.auto_run = 0;\n        ud.config.JoystickAimAssist = ud.config.JoystickAimWeight = ud.config.JoystickViewCentering = 0;\n        webos_controller_preset_old = false;\n    }\n\n#ifdef __ANDROID__"],
  ["    if (ud.setup.usejoystick)\n    {\n        for (int dummy=0; dummy<MAXJOYBUTTONSANDHATS; dummy++)",
   "    if (ud.setup.usejoystick)\n    {\n        SCRIPT_PutNumber(ud.config.scripthandle, \"Controls\", \"WebOSControllerPreset\", 2, FALSE, FALSE);\n        for (int dummy=0; dummy<MAXJOYBUTTONSANDHATS; dummy++)"],
])

# Textures are still preloaded, but each progress screen waits for the GPU.
# Redraw it four times a second instead of once per rendered frame.
patch_once("source/duke3d/src/premap.cpp", [
  ["    int i = 0;\n\n    while (cnt < g_precacheCount)", "    int i = 0;\n    uint32_t lastProgress = cacheStartTime;\n\n    while (cnt < g_precacheCount)"],
  ["        if (cntDisplayed+(i&7) < cnt-(i&7) && engineFPSLimit(true))\n        {\n            int const percentComplete = min(100, tabledivide32(100 * cntDisplayed, g_precacheCount));\n            cntDisplayed = logapproach(cntDisplayed, cnt);\n            pctDisplayed = logapproach(pctDisplayed, percentComplete);\n",
   "        if (cntDisplayed < cnt && timerGetTicks() - lastProgress >= 250)\n        {\n            cntDisplayed = cnt;\n            pctDisplayed = min(100, tabledivide32(100 * cntDisplayed, g_precacheCount));\n"],
  ["            G_DoLoadScreen(tempbuf, pctDisplayed);\n", "            G_DoLoadScreen(tempbuf, pctDisplayed);\n            lastProgress = timerGetTicks();\n"],
])

# Preset 1 (0.0.11/0.0.12) had crouch on B. Move it to the right stick in saved
# bindings too, but only where that old default is still unchanged.
patch_once("source/duke3d/src/config.cpp", [
  ["    for (i=0; i<MAXJOYBUTTONSANDHATS; i++)\n    {\n        CONTROL_MapButton(ud.config.JoystickFunctions[i][0], i, 0, controldevice_joystick);\n        CONTROL_MapButton(ud.config.JoystickFunctions[i][1], i, 1,  controldevice_joystick);",
   "    if (preset == 1 && ud.config.JoystickFunctions[CONTROLLER_BUTTON_B][0] == gamefunc_Crouch\n        && ud.config.JoystickFunctions[CONTROLLER_BUTTON_RIGHTSTICK][0] == gamefunc_Center_View)\n    {\n        ud.config.JoystickFunctions[CONTROLLER_BUTTON_B][0] = gamefunc_Center_View;\n        ud.config.JoystickFunctions[CONTROLLER_BUTTON_RIGHTSTICK][0] = gamefunc_Toggle_Crouch;\n    }\n\n    for (i=0; i<MAXJOYBUTTONSANDHATS; i++)\n    {\n        CONTROL_MapButton(ud.config.JoystickFunctions[i][0], i, 0, controldevice_joystick);\n        CONTROL_MapButton(ud.config.JoystickFunctions[i][1], i, 1,  controldevice_joystick);"],
])

# Menu language: follow the TV unless another language is picked in the menu.
# "Locale" from earlier builds is ignored, they always stored "en".
(root / "source/duke3d/src/webos_locale_de.h").write_text(
    (Path(__file__).resolve().parent.parent / "src/eduke-locale-de.h").read_text())
patch_once("source/duke3d/src/config.cpp", [
  ["#include \"_functio.h\"", "#include \"_functio.h\"\n#include \"webos_locale_de.h\"\nextern \"C\" int webos_ui_german(void);\n\nstatic const char *webos_tv_locale(void)\n{\n    static bool defined;\n    if (!defined)\n    {\n        defined = true;\n        LocalePtr_t const de = localeGetPtr(\"de\");\n        for (auto const &label : webos_german)\n            localeMaybeDefineMapping(de, label.en, label.de);\n    }\n    return webos_ui_german() ? \"de\" : \"en\";\n}"],
  ["    if (ud.config.scripthandle < 0)\n        return -1;\n\n    char commmacro[]", "    localeSetCurrent(webos_tv_locale());\n\n    if (ud.config.scripthandle < 0)\n        return -1;\n\n    char commmacro[]"],
  ["    char locale[64] = \"en\";\n    SCRIPT_GetString(ud.config.scripthandle, \"Misc\", \"Locale\", &locale[0]);\n    localeSetCurrent(locale);",
   "    char locale[64] = \"auto\";\n    SCRIPT_GetString(ud.config.scripthandle, \"Misc\", \"WebOSLocale\", &locale[0]);\n    localeSetCurrent(Bstrcmp(locale, \"auto\") ? locale : webos_tv_locale());"],
  ["    SCRIPT_PutString(ud.config.scripthandle, \"Misc\", \"Locale\", locale ? locale : \"en\");",
   "    SCRIPT_PutString(ud.config.scripthandle, \"Misc\", \"WebOSLocale\", !locale || !Bstrcmp(locale, webos_tv_locale()) ? \"auto\" : locale);"],
])
patch_once("source/duke3d/src/menus.cpp", [
  ["Bsprintf(tempbuf, \"Load last game:\\n\\\"%s\\\"\",", "Bsprintf(tempbuf, localeLookup(\"Load last game:\\n\\\"%s\\\"\"),"],
  ["Bsprintf(tempbuf, \"Load game:\\n\\\"%s\\\"\",", "Bsprintf(tempbuf, localeLookup(\"Load game:\\n\\\"%s\\\"\"),"],
  ["Bsprintf(tempbuf, \"Delete saved game:\\n\\\"%s\\\"?\",", "Bsprintf(tempbuf, localeLookup(\"Delete saved game:\\n\\\"%s\\\"?\"),"],
  ["Bsprintf(tempbuf, \"to %s\", g_currentMenu == MENU_JOYSTICKAXIS ? M_JOYSTICKAXIS.title : entry->name);", "Bsprintf(tempbuf, localeLookup(\"to %s\"), localeLookup(g_currentMenu == MENU_JOYSTICKAXIS ? M_JOYSTICKAXIS.title : entry->name));"],
])
patch_once("source/duke3d/src/premap.cpp", [
  ["Bsprintf(tempbuf, \"Loaded %d%% (%d/%d textures)\\n\",", "Bsprintf(tempbuf, localeLookup(\"Loaded %d%% (%d/%d textures)\\n\"),"],
])
