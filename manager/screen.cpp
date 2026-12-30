#include "api.hpp"
#include "../src/webos-lifecycle.hpp"
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <fstream>
#include "font.h"

static string address() {
    ifaddrs *list=nullptr;
    string result;
    if (!getifaddrs(&list)) {
        for(auto p=list;p;p=p->ifa_next) {
            if (!p->ifa_addr || p->ifa_addr->sa_family!=AF_INET) continue;
            auto ip=reinterpret_cast<sockaddr_in*>(p->ifa_addr)->sin_addr;
            if ((ntohl(ip.s_addr)>>24)==127) continue;
            result=inet_ntoa(ip);
            if (!strncmp(p->ifa_name,"eth",3) || !strncmp(p->ifa_name,"wlan",4)) break;
        }
        freeifaddrs(list);
    }
    return result;
}

static void line(SDL_Renderer *r,int y,const string& text,bool accent=false) {
    SDL_SetRenderDrawColor(r,255,accent?174:245,accent?54:231,255);
    int x=85;
    for (unsigned char c:text) {
        if (x>1190) break;
        const auto& g=glyphs[(c<32 || c>126?'?':c)-32];
        for(int j=0;j<34;j++)
            for(int i=0;i<18;i++) if(g[j]&(1u<<i)) SDL_RenderDrawPoint(r,x+i,y+j);
        x+=18;
    }
}

static string getPin() {
    unsigned int random=0;
    std::ifstream input("/dev/urandom",std::ios::binary);
    if(!input.read(reinterpret_cast<char*>(&random),sizeof random)) return "";
    return std::to_string(100000000+random%100000000).substr(1);
}

extern "C" int choose_storage(char *data,size_t capacity) {
    const char* pref="storage.txt";
    string remembered;
    std::ifstream saved(pref);
    std::getline(saved,remembered);
    string id=remembered.empty()?"TV":remembered;
    string legacy=data;
    bool custom=legacy!=internal;
    if (custom && remembered.empty()) id="Custom";
    if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMECONTROLLER)) {
        fprintf(stderr,"Storage UI: %s\n",SDL_GetError());
        SDL_Quit();
        return 0;
    }
    auto win=SDL_CreateWindow("NNBuild",0,0,1920,1080,SDL_WINDOW_FULLSCREEN_DESKTOP);
    auto r=win?SDL_CreateRenderer(win,-1,0):nullptr;
    if (!r) {
        fprintf(stderr,"Storage renderer: %s\n",SDL_GetError());
        if (win) SDL_DestroyWindow(win);
        SDL_Quit();
        return 0;
    }
    SDL_RenderSetLogicalSize(r,1280,720);
    Manager m;
    string pin=getPin();
    m.setup(pin);
    int port=pin.empty()?-1:m.server.bind_to_any_port("0.0.0.0");
    std::thread worker;
    if(port>0) worker=std::thread([&]{m.server.listen_after_bind();});
    Roots volumes;
    bool playable=false,writable=false,quit=false,launch=false;
    unsigned long long freeMB=0;
    Uint32 start=SDL_GetTicks(),refresh=0;
    string ip;
    SDL_GameController* pad=nullptr;
    WebOSLifecycle lifecycle;
    Uint32 hiddenAt=0;
    while(!quit && !launch) {
        bool ok=false;
        int direction=0;
        SDL_Event e;
        while(lifecycle.poll(e, [&] {
            hiddenAt=SDL_GetTicks();
            ok=false;
            direction=0;
        }, [&] {
            start+=SDL_GetTicks()-hiddenAt;
            refresh=0;
        })) {
            if(e.type==SDL_QUIT) quit=true;
            if(e.type==SDL_CONTROLLERDEVICEADDED && !pad) pad=SDL_GameControllerOpen(e.cdevice.which);
            if(e.type==SDL_CONTROLLERBUTTONDOWN) {
                switch(e.cbutton.button) {
                    case SDL_CONTROLLER_BUTTON_DPAD_LEFT: direction=-1; break;
                    case SDL_CONTROLLER_BUTTON_DPAD_RIGHT: direction=1; break;
                    case SDL_CONTROLLER_BUTTON_A: ok=true; break;
                    case SDL_CONTROLLER_BUTTON_B: quit=true; break;
                    default: m.active=true;
                }
            }
            if(e.type==SDL_KEYDOWN) {
                switch(e.key.keysym.sym) {
                    case SDLK_LEFT: direction=-1; break;
                    case SDLK_RIGHT: direction=1; break;
                    case SDLK_RETURN: case SDLK_KP_ENTER: ok=true; break;
                    case SDLK_ESCAPE: case SDLK_AC_BACK: case SDLK_BACKSPACE: quit=true; break;
                    default: m.active=true;
                }
            }
        }
        if(quit) break;
        Uint32 now=SDL_GetTicks();
        std::unique_lock<std::mutex> lock(m.operations,std::try_to_lock);
        if(lock && (direction || ok || !refresh || now-refresh>=1000 || !m.selection.empty())) {
            refresh=now;
            ip=address();
            volumes=discover();
            if(custom) volumes["Custom"]=legacy;
            if(!m.selection.empty()) { id=m.selection; m.selection.clear(); }
            if(!volumes.count(id)) { id="TV"; m.active=true; }
            if(direction) {
                m.active=true;
                auto it=volumes.find(id);
                if(direction<0) { if(it==volumes.begin()) it=volumes.end(); --it; }
                else if(++it==volumes.end()) it=volumes.begin();
                id=it->first;
            }
            playable=writable=false;
            freeMB=0;
            try {
                Folder d(volumes.at(id));
                playable=d.playable();
                writable=d.rw;
                freeMB=d.available()/1048576;
            } catch(const std::exception&) {}
            if(!playable) m.active=true;
        }
        int seconds=std::max(0,6-int((now-start)/1000));
        if(lock && playable && (ok || (!seconds && !m.active))) launch=true;
        if(lock) lock.unlock();
        SDL_SetRenderDrawColor(r,18,20,23,255);
        SDL_RenderClear(r);
        line(r,70,"NNBUILD   /   DUKE NUKEM 3D",true);
        line(r,155,"<   "+id+"   >");
        line(r,205,std::to_string(freeMB)+" MiB free   "+(writable?"Writable":"Read only / unavailable"));
        line(r,270,playable?"DUKE3D.GRP ready":"Add DUKE3D.GRP to the duke3d folder",true);
        line(r,360,"Manage files from a PC on your trusted home network");
        line(r,415,port>0 && !ip.empty()?"http://"+ip+":"+std::to_string(port)+"   PIN "+pin:"Web manager offline",true);
        line(r,530,"Left / Right: storage     OK: play     Back: exit");
        if(!m.active) line(r,590,"Starting in "+std::to_string(seconds)+"s - press Down to stay");
        SDL_RenderPresent(r);
        SDL_Delay(60);
    }
    if(worker.joinable()) { m.server.stop(); worker.join(); }
    if(pad) SDL_GameControllerClose(pad);
    SDL_DestroyRenderer(r);
    SDL_DestroyWindow(win);
    SDL_Quit();
    if(quit || volumes.at(id).size()>=capacity) return 1;
    strcpy(data,volumes.at(id).c_str());
    std::ofstream(pref)<<id<<"\n";
    return 0;
}
