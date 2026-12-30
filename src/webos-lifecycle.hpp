#pragma once
#include <SDL.h>

// Stay inside the event pump while hidden. Keep processing device changes
// and releases, but never let a background button press start a game.
class WebOSLifecycle {
    bool hidden = false;
    bool saver = false;
public:
    template<class Pause, class Resume>
    bool poll(SDL_Event &e, Pause pauseApp, Resume resumeApp) {
        for (;;) {
            if (hidden) {
                if (!SDL_WaitEventTimeout(&e, 250)) continue;
            } else if (!SDL_PollEvent(&e)) return false;

            const int windowEvent = e.type == SDL_WINDOWEVENT ? e.window.event : -1;
            if (e.type == SDL_QUIT || e.type == SDL_APP_TERMINATING ||
                windowEvent == SDL_WINDOWEVENT_CLOSE) {
                hidden = false;
                e.type = SDL_QUIT;
                return true;
            }
            if (e.type == SDL_APP_DIDENTERBACKGROUND || windowEvent == SDL_WINDOWEVENT_MINIMIZED) {
                if (!hidden) {
                    hidden = true;
                    saver = SDL_IsScreenSaverEnabled();
                    pauseApp();
                    SDL_EnableScreenSaver();
                }
                continue;
            }
            if (e.type == SDL_APP_DIDENTERFOREGROUND || windowEvent == SDL_WINDOWEVENT_RESTORED) {
                if (hidden) {
                    hidden = false;
                    if (!saver) SDL_DisableScreenSaver();
                    resumeApp();
                }
                continue;
            }
            if (!hidden || e.type == SDL_KEYUP || e.type == SDL_MOUSEBUTTONUP ||
                e.type == SDL_CONTROLLERBUTTONUP || e.type == SDL_JOYBUTTONUP ||
                e.type == SDL_CONTROLLERDEVICEADDED || e.type == SDL_CONTROLLERDEVICEREMOVED ||
                e.type == SDL_JOYDEVICEADDED || e.type == SDL_JOYDEVICEREMOVED ||
                e.type == SDL_WINDOWEVENT) return true;
            if (e.type == SDL_DROPFILE || e.type == SDL_DROPTEXT) SDL_free(e.drop.file);
        }
    }
};
