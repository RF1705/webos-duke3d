#pragma once
#include <cstring>
#include <dirent.h>
#include <fcntl.h>
#include <mntent.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <stdexcept>
#include <sys/stat.h>

using std::string;
using Roots = std::map<string,string>;
constexpr auto internal = "/media/developer/duke3d";
constexpr auto network = "/media/developer/network-storage/";
constexpr auto partial = ".nn-upload-";

inline void check(bool ok, const char *why = "Storage operation failed") {
    if (!ok) throw std::runtime_error(why);
}
struct File {
    int fd;
    explicit File(int n): fd(n) { check(n >= 0, "Unavailable or permission denied"); }
    File(const File&) = delete;
    ~File() { close(fd); }
};
inline bool valid(const string& s) {
    return !s.empty() && s[0]!='.' && s!="data-directory.txt" &&
           s.find_first_of("/\\")==string::npos &&
           s.find_first_of("\r\n\t")==string::npos && s.find(char(0))==string::npos;
}
inline Roots discover() {
    Roots roots{{"TV",internal}};
    FILE *f=setmntent("/proc/mounts","r");
    if (!f) return roots;
    char buf[8192];
    mntent m;
    while (getmntent_r(f,&m,buf,sizeof buf)) {
        string p=m.mnt_dir;
        if (!p.find(network) && valid(p.substr(strlen(network))))
            roots["NAS "+p.substr(strlen(network))]=p+"/duke3d";
        if (!p.find("/tmp/usb/")) {
            string sub=p.substr(9);
            auto i=sub.find('/');
            if (i!=string::npos && valid(sub.substr(0,i)) && valid(sub.substr(i+1)))
                roots["USB "+sub]=p+"/duke3d";
        }
    }
    endmntent(f);
    return roots;
}
constexpr int directory=O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC;
struct Folder: File {
    bool missing=false;
    struct statvfs space{};
    bool rw=false;
    Folder(const string& base,const string& path="",bool create=false):
        File(open("/",directory)) {
        size_t pos=1;
        while (pos<base.size()) {
            auto end=base.find('/',pos);
            string part=base.substr(pos,end-pos);
            if (end==string::npos && create && mkdirat(fd,part.c_str(),0755))
                check(errno==EEXIST);
            int next=openat(fd,part.c_str(),directory);
            if (next<0 && errno==ENOENT && end==string::npos && !create && path.empty()) {
                missing=true;
                break;
            }
            descend(next);
            if (end==string::npos) break;
            pos=end+1;
        }
        pos=0;
        while (pos<path.size()) {
            auto end=path.find('/',pos);
            auto part=path.substr(pos,end-pos);
            check(valid(part));
            if (create && mkdirat(fd,part.c_str(),0755)) check(errno==EEXIST);
            descend(openat(fd,part.c_str(),directory));
            if (end==string::npos) break;
            pos=end+1;
        }
        rw=!fstatvfs(fd,&space) && !(space.f_flag&ST_RDONLY) &&
           !faccessat(fd,".",W_OK|X_OK,0);
    }
    void descend(int next) {
        check(next>=0,"Directory unavailable");
        close(fd);
        fd=next;
    }
    unsigned long long available() const {
        return (unsigned long long)space.f_bavail*space.f_frsize;
    }
    bool playable() const {
        if (missing) return false;
        for (auto name: {"duke3d.grp","DUKE3D.GRP"}) {
            struct stat st{};
            if (!fstatat(fd,name,&st,AT_SYMLINK_NOFOLLOW) && S_ISREG(st.st_mode)
                && st.st_size>0 && !faccessat(fd,name,R_OK,0)) return true;
        }
        return false;
    }
};
inline void publish(int dir,const string& tmp,const string& dest) {
    // Older TV kernels and some network filesystems lack RENAME_NOREPLACE.
#ifdef SYS_renameat2
    if (!syscall(SYS_renameat2,dir,tmp.c_str(),dir,dest.c_str(),1)) return;
    check(errno==ENOSYS || errno==EINVAL || errno==EOPNOTSUPP,"Cannot rename or destination exists");
#endif
    struct stat st{};
    check(fstatat(dir,dest.c_str(),&st,AT_SYMLINK_NOFOLLOW)<0 && errno==ENOENT,
          "Destination exists");
    check(!renameat(dir,tmp.c_str(),dir,dest.c_str()));
}
struct Transfer {
    int dir;
    string name;
    int fd=-1;
    unsigned long long remaining;
    Transfer(const Folder& d,unsigned long long size):dir(d.fd),remaining(size) {
        check(d.rw && !d.missing,"Read-only folder");
        check(size<=d.available(),"Insufficient free space");
        for (int i=0;i<100 && fd<0;i++) {
            name=partial+std::to_string(getpid())+"-"+std::to_string(i);
            fd=openat(dir,name.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0644);
            if (fd<0) check(errno==EEXIST);
        }
        check(fd>=0);
    }
    ~Transfer() {
        if (fd>=0) close(fd);
        if (!name.empty()) unlinkat(dir,name.c_str(),0);
    }
    bool append(const char* p,size_t n) {
        if (n>remaining) return false;
        while (n) {
            ssize_t k=write(fd,p,n);
            if (k<0 && errno==EINTR) continue;
            if (k<=0) return false;
            p+=k; n-=k; remaining-=k;
        }
        return true;
    }
    void finish(const string& dest) {
        check(valid(dest) && !remaining && !fsync(fd),"Incomplete transfer");
        int result=close(fd);
        fd=-1;
        check(!result);
        publish(dir,name,dest);
        name.clear();
    }
};
