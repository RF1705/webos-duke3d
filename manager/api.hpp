#pragma once
#define CPPHTTPLIB_THREAD_POOL_COUNT 3
#include "httplib.h"
#include "storage.hpp"
#include <atomic>
#include <mutex>
#include <functional>
#include "page.h"

struct Manager {
    std::function<Roots()> roots=discover;
    std::mutex operations;
    std::atomic<bool> active{false};
    string selection;
    httplib::Server server;

    void setup(string pin) {
        server.set_payload_max_length(0xffffffffu);
        server.set_default_headers({{"Cache-Control","no-store"},{"X-Content-Type-Options","nosniff"},
            {"Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'"}});
        server.Get("/",[](auto&,auto& res){res.set_content(page,"text/html; charset=utf-8");});
        server.Post("/api",[this,pin](const httplib::Request& req,httplib::Response& res,
                                      const httplib::ContentReader& read) {
            if (req.get_header_value("X-PIN")!=pin) {
                std::this_thread::sleep_for(std::chrono::seconds(1));
                res.status=403; return;
            }
            active=true;
            std::lock_guard<std::mutex> guard(operations);
            try {
                auto p=[&](const char* key){return req.get_param_value(key);};
                string op=p("op"),id=p("id"),path=p("path"),name=p("name"),to=p("to");
                auto volumes=roots();
                string result;
                if (op=="roots") {
                    for (auto& v:volumes) {
                        bool writable=false;
                        try { writable=Folder(v.second).rw; } catch(const std::exception&) {}
                        result+=v.first+"\t"+(writable?"1":"0")+"\n";
                    }
                } else {
                    check(volumes.count(id));
                    auto base=volumes.at(id);
                    Folder d(base,path,path.empty() && (op=="upload" || op=="mkdir"));
                    if (op=="list") {
                        result=std::to_string(d.rw)+"\t"+std::to_string(d.available())+
                            "\t"+std::to_string(path.empty() && d.playable())+"\n";
                        if (!d.missing) {
                            std::unique_ptr<DIR,int(*)(DIR*)> entries(fdopendir(dup(d.fd)),closedir);
                            check(bool(entries));
                            while (auto e=readdir(entries.get())) {
                                struct stat st{};
                                if (!valid(e->d_name) || fstatat(d.fd,e->d_name,&st,AT_SYMLINK_NOFOLLOW)) continue;
                                if (S_ISDIR(st.st_mode) || S_ISREG(st.st_mode))
                                    result+=(S_ISDIR(st.st_mode)?string("D"):std::to_string(st.st_size))+"\t"+e->d_name+"\n";
                            }
                        }
                    } else if (op=="select") {
                        check(path.empty() && d.playable());
                        selection=id;
                    } else {
                        check(valid(name) && !d.missing);
                        auto n=name.c_str();
                        if (op=="upload") {
                            check(req.has_header("Content-Length") && !req.has_header("Transfer-Encoding"));
                            Transfer t(d,std::stoull(req.get_header_value("Content-Length")));
                            if (t.remaining) check(read([&](const char* b,size_t z){return t.append(b,z);}));
                            t.finish(name);
                        } else if (op=="mkdir") {
                            check(d.rw && !mkdirat(d.fd,n,0755));
                        } else {
                            struct stat st{};
                            check(!fstatat(d.fd,n,&st,AT_SYMLINK_NOFOLLOW));
                            check(S_ISDIR(st.st_mode) || S_ISREG(st.st_mode));
                            if (op=="delete") {
                                check(d.rw && !unlinkat(d.fd,n,S_ISDIR(st.st_mode)?AT_REMOVEDIR:0));
                            } else if (op=="rename") {
                                check(d.rw && valid(to));
                                publish(d.fd,name,to);
                            } else {
                                check(S_ISREG(st.st_mode));
                                auto src=std::make_shared<File>(openat(d.fd,n,O_RDONLY|O_NOFOLLOW|O_NONBLOCK));
                                check(!fstat(src->fd,&st) && S_ISREG(st.st_mode) && (uint64_t)st.st_size<=SIZE_MAX);
                                if (op=="download") {
                                    res.set_content_provider(st.st_size,"application/octet-stream",
                                        [src](size_t pos,size_t len,httplib::DataSink& sink){
                                            char buf[32768];
                                            auto k=pread(src->fd,buf,std::min(len,sizeof buf),pos);
                                            return k>0 && sink.write(buf,k);
                                        });
                                    return;
                                }
                                check(op=="copy" && volumes.count(to) && to!=id);
                                Folder target(volumes.at(to),path,true);
                                Transfer t(target,st.st_size);
                                char buf[32768];
                                while (t.remaining) {
                                    auto k=::read(src->fd,buf,sizeof buf);
                                    check(k>0 && t.append(buf,k));
                                }
                                t.finish(name);
                            }
                        }
                    }
                }
                res.set_content(result,"text/plain");
            } catch (const std::exception& e) {
                res.status=400;
                res.set_content(e.what(),"text/plain");
            }
        });
    }
};
