#include "../src/webos-lifecycle.hpp"
#include <cassert>
#include <deque>
static std::deque<SDL_Event> events;
static bool saver;
static int waits;
int SDL_PollEvent(SDL_Event *e) {
    if (events.empty()) return 0;
    *e=events.front(); events.pop_front(); return 1;
}
int SDL_WaitEventTimeout(SDL_Event *e,int timeout) {
    assert(!events.empty() && timeout>0);
    if (++waits==1) return 0;
    return SDL_PollEvent(e);
}
SDL_bool SDL_IsScreenSaverEnabled() { return saver ? SDL_TRUE : SDL_FALSE; }
void SDL_EnableScreenSaver() { saver=true; }
void SDL_DisableScreenSaver() { saver=false; }
void SDL_free(void *) { assert(false); }
static void sendEvent(Uint32 type, Uint8 window=0) {
    SDL_Event e={}; e.type=type; e.window.event=window; events.push_back(e);
}
int main() {
    WebOSLifecycle state;
    int pauses=0, resumes=0;
    SDL_Event e;
    auto poll=[&] { return state.poll(e,[&]{++pauses;},[&]{++resumes;}); };
    sendEvent(SDL_WINDOWEVENT,SDL_WINDOWEVENT_FOCUS_LOST);
    assert(poll() && !pauses);
    sendEvent(SDL_WINDOWEVENT,SDL_WINDOWEVENT_MINIMIZED);
    sendEvent(SDL_APP_DIDENTERBACKGROUND);
    sendEvent(SDL_CONTROLLERBUTTONDOWN);
    sendEvent(SDL_KEYUP);
    sendEvent(SDL_WINDOWEVENT,SDL_WINDOWEVENT_RESTORED);
    sendEvent(SDL_APP_DIDENTERFOREGROUND);
    assert(poll() && e.type==SDL_KEYUP && saver && pauses==1 && !resumes);
    assert(!poll() && !saver && resumes==1);
    saver=true;
    sendEvent(SDL_APP_DIDENTERBACKGROUND);
    sendEvent(SDL_APP_DIDENTERFOREGROUND);
    assert(!poll() && saver && pauses==2 && resumes==2);
    sendEvent(SDL_APP_DIDENTERBACKGROUND);
    sendEvent(SDL_APP_TERMINATING);
    assert(poll() && e.type==SDL_QUIT && resumes==2);
}
