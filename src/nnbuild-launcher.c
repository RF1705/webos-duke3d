/* Startup for the NNBuild package: working directory, log, game data and
 * environment. Called by NNBuild's own main() before anything else. */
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
#define STATE_DIR "/media/developer/nnbuild-state"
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

static int make_dir(const char *dir)
{
    if (!mkdir(dir, 0755) || errno == EEXIST) return 0;
    perror(dir);
    return 1;
}

static int set_environment(void)
{
    if (env_default("APPID", "com.rf1705.nnbuild") ||
        env_default("XDG_RUNTIME_DIR", "/tmp/xdg") ||
        setenv("SDL_WEBOS_ACCESS_POLICY_KEYS_BACK", "true", 1) ||
        env_default("SDL_VIDEODRIVER", "wayland") ||
        env_default("SDL_AUDIODRIVER", "pulseaudio") ||
        env_default("LIBGL_ES", "2")) {
        perror("setenv");
        return 1;
    }
    return 0;
}

extern int choose_storage(char *, size_t);

int webos_nnbuild_prepare(int *argc, char ***argv)
{
    static char search[PATH_MAX + 3], group[16];
    static char *args[9];
    char data[PATH_MAX] = DATA_DIR, path[PATH_MAX];

    /* webOS passes launch metadata as JSON. Options mean that NNBuild started
     * itself again to join, host or leave a match: the working directory and
     * the environment are already right, and the options must stay. */
    int const again = *argc > 1 && (*argv)[1][0] == '-';

    if (make_dir(DATA_DIR) || make_dir(STATE_DIR)) return 1;
    if (join(path, sizeof(path), STATE_DIR, "launcher.log")) return 1;
    if (!again) rename(path, STATE_DIR "/launcher.log.old");
    int logfd = open(path, O_WRONLY | O_CREAT | O_APPEND | O_NOFOLLOW | (again ? 0 : O_TRUNC), 0644);
    if (logfd < 0) { perror("open launcher.log"); return 1; }
    if (dup2(logfd, STDERR_FILENO) < 0 || dup2(logfd, STDOUT_FILENO) < 0) {
        perror("dup2 launcher.log");
        close(logfd);
        return 1;
    }
    if (logfd > STDERR_FILENO) close(logfd);
    setvbuf(stdout, NULL, _IOLBF, 0);
    printf("webOS %s: pid=%ld uid=%ld gid=%ld state=%s\n", again ? "restart" : "startup",
           (long)getpid(), (long)getuid(), (long)getgid(), STATE_DIR);
    if (chdir(STATE_DIR)) { perror("chdir " STATE_DIR); return 1; }
    if (set_environment()) return 1;
    if (again) return 0;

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

    if (choose_storage(data, sizeof(data))) return 1;
    strcpy(group, "duke3d.grp");
    if (join(path, sizeof(path), data, group)) return 1;
    if (access(path, R_OK)) {
        strcpy(group, "DUKE3D.GRP");
        if (join(path, sizeof(path), data, group) || access(path, R_OK)) {
            fprintf(stderr, "Missing readable duke3d.grp in %s\n", data);
            return 1;
        }
    }

    snprintf(search, sizeof(search), "-j%s", data);
    printf("data=%s; group=%s\n", data, group);
    int n = 0;
    args[n++] = (*argv)[0];
    args[n++] = "-usecwd";
    args[n++] = "--skip-menu";
    args[n++] = "--game";
    args[n++] = "duke";
    args[n++] = search;
    args[n++] = "-gamegrp";
    args[n++] = group;
    args[n] = NULL;
    *argc = n;
    *argv = args;
    return 0;
}
