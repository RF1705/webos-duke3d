#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef DATA_DIR
#define DATA_DIR "/media/developer/duke3d"
#endif

static int join(char *out, size_t size, const char *dir, const char *name)
{
    int n = snprintf(out, size, "%s/%s", dir, name);
    return n >= 0 && (size_t)n < size ? 0 : -1;
}

static int env_default(const char *name, const char *value)
{
    const char *current = getenv(name);
    return current && *current ? 0 : setenv(name, value, 1);
}

int main(int argc, char **argv)
{
    char app[PATH_MAX], binary[PATH_MAX], lib[PATH_MAX], data[PATH_MAX];
    char grp[PATH_MAX], search[PATH_MAX + 3];
    ssize_t n = readlink("/proc/self/exe", app, sizeof(app) - 1);
    if (n > 0 && (size_t)n < sizeof(app) - 1) {
        app[n] = '\0';
    } else if (argc > 0 && argv[0][0] == '/' && strlen(argv[0]) < sizeof(app)) {
        /* /proc/self/exe may be unavailable in the native app jail. */
        strcpy(app, argv[0]);
    } else {
        fprintf(stderr, "Cannot determine launcher directory\n");
        return 1;
    }
    char *slash = strrchr(app, '/');
    if (!slash) return 1;
    *slash = '\0';
    if (join(binary, sizeof(binary), app, "duke3d") ||
        join(lib, sizeof(lib), app, "lib")) return 1;

    if (mkdir(DATA_DIR, 0755) && errno != EEXIST) {
        perror("mkdir " DATA_DIR);
        return 1;
    }
    if (chdir(DATA_DIR)) { perror("chdir " DATA_DIR); return 1; }
    int logfd = open("launcher.log", O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0644);
    if (logfd < 0) { perror("open launcher.log"); return 1; }
    if (dup2(logfd, STDERR_FILENO) < 0 || dup2(logfd, STDOUT_FILENO) < 0) {
        perror("dup2 launcher.log");
        close(logfd);
        return 1;
    }
    if (logfd > STDERR_FILENO) close(logfd);
    setvbuf(stdout, NULL, _IOLBF, 0);

    strcpy(data, DATA_DIR);
    FILE *f = fopen("data-directory.txt", "r");
    if (f) {
        if (!fgets(data, sizeof(data), f) || data[0] != '/' ||
            (!strchr(data, '\n') && !feof(f))) {
            fprintf(stderr, "Invalid absolute path in data-directory.txt\n");
            fclose(f);
            return 1;
        }
        fclose(f);
        data[strcspn(data, "\r\n")] = '\0';
    }

    const char *name = "duke3d.grp";
    if (join(grp, sizeof(grp), data, name)) return 1;
    if (access(grp, R_OK)) {
        name = "DUKE3D.GRP";
        if (join(grp, sizeof(grp), data, name) || access(grp, R_OK)) {
            fprintf(stderr, "Missing readable duke3d.grp in %s\n", data);
            return 1;
        }
    }

    /* Upstream portable mode: leave config and saves in our local directory. */
    f = fopen("user_profiles_disabled", "a");
    if (!f) { perror("user_profiles_disabled"); return 1; }
    fclose(f);
    if (setenv("DUKE3DGRP", name, 1) ||
        setenv("LD_LIBRARY_PATH", lib, 1) ||
        env_default("APPID", "com.rf1705.jfduke3d") ||
        env_default("XDG_RUNTIME_DIR", "/tmp/xdg") ||
        setenv("SDL_WEBOS_ACCESS_POLICY_KEYS_BACK", "true", 1) ||
        env_default("SDL_VIDEODRIVER", "wayland") ||
        env_default("SDL_AUDIODRIVER", "pulseaudio")) {
        perror("setenv");
        return 1;
    }
    snprintf(search, sizeof(search), "-j%s", data);
    printf("Launching %s; data=%s; group=%s\n", binary, data, name);
    char *args[] = { binary, search, NULL };
    execv(binary, args);
    perror("execv");
    return 1;
}
