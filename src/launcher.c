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
#ifndef STATE_DIR
#define STATE_DIR "/media/developer/duke3d-state"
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

/* Use the original data directory when possible; a root-created data folder
 * must not prevent a non-root native app from writing its settings. */
static int open_state(const char *dir)
{
    char path[PATH_MAX];
    const char *files[] = {"duke3d.log", "duke3d.cfg", "grpfiles.cache",
                           "user_profiles_disabled", NULL};
    if (access(dir, W_OK | X_OK) < 0) return -1;
    for (int i = 0; files[i]; ++i) {
        if (join(path, sizeof(path), dir, files[i])) return -1;
        if (access(path, F_OK) == 0 && access(path, W_OK) < 0) return -1;
    }
    if (join(path, sizeof(path), dir, "launcher.log")) return -1;
    return open(path, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0644);
}

/* Called by JFBuild's actual main() before SDL_Init. Keep the executable
 * registered by webOS running throughout startup; never exec another process. */
int webos_prepare(int *argc, char ***argv)
{
    char data[PATH_MAX], grp[PATH_MAX], path[PATH_MAX];
    static char search[PATH_MAX + 3];
    static char *args[3];
    const char *state = DATA_DIR;

    if (mkdir(DATA_DIR, 0755) && errno != EEXIST) {
        perror("mkdir " DATA_DIR);
        return 1;
    }
    int logfd = open_state(state);
    if (logfd < 0) {
        state = STATE_DIR;
        if (mkdir(state, 0755) && errno != EEXIST) {
            perror("mkdir " STATE_DIR);
            return 1;
        }
        logfd = open_state(state);
    }
    if (logfd < 0) { perror("open launcher.log"); return 1; }
    if (dup2(logfd, STDERR_FILENO) < 0 || dup2(logfd, STDOUT_FILENO) < 0) {
        perror("dup2 launcher.log");
        close(logfd);
        return 1;
    }
    if (logfd > STDERR_FILENO) close(logfd);
    setvbuf(stdout, NULL, _IOLBF, 0);
    printf("webOS startup: uid=%ld gid=%ld state=%s\n",
           (long)getuid(), (long)getgid(), state);
    if (chdir(state)) { perror("chdir state"); return 1; }

    strcpy(data, DATA_DIR);
    if (join(path, sizeof(path), DATA_DIR, "data-directory.txt")) return 1;
    FILE *f = fopen(path, "r");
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

    f = fopen("user_profiles_disabled", "a");
    if (!f) { perror("user_profiles_disabled"); return 1; }
    fclose(f);
    if (setenv("DUKE3DGRP", name, 1) ||
        env_default("APPID", "com.rf1705.jfduke3d") ||
        env_default("XDG_RUNTIME_DIR", "/tmp/xdg") ||
        setenv("SDL_WEBOS_ACCESS_POLICY_KEYS_BACK", "true", 1) ||
        env_default("SDL_VIDEODRIVER", "wayland") ||
        env_default("SDL_AUDIODRIVER", "pulseaudio")) {
        perror("setenv");
        return 1;
    }
    snprintf(search, sizeof(search), "-j%s", data);
    printf("Starting engine in-process; data=%s; group=%s\n", data, name);
    /* Ignore webOS JSON launch metadata; JFDuke expects its own CLI options. */
    args[0] = (*argv)[0];
    args[1] = search;
    args[2] = NULL;
    *argc = 2;
    *argv = args;
    return 0;
}
