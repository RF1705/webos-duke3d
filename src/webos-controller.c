/* webOS SNES input and player-1 LED integration, using the same SDL mappings
 * and Bluetooth HID protocol as RF1705/SonicWebMania. */
#define _POSIX_C_SOURCE 200809L
#include <SDL.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/wait.h>
#include <unistd.h>

extern char **environ;
static pid_t led_pid = -1;
static Uint32 led_deadline;
static SDL_JoystickID led_instance = -1;
static unsigned sequence;

void webos_controller_hints(void)
{
    SDL_SetHintWithPriority(SDL_HINT_LINUX_JOYSTICK_CLASSIC, "1", SDL_HINT_DEFAULT);
    SDL_SetHintWithPriority(SDL_HINT_WEBOS_HIDAPI_IGNORE_BLUETOOTH_DEVICES,
                            "0x057e/0x2017", SDL_HINT_DEFAULT);
}

void webos_controller_mappings(void)
{
    SDL_GameControllerAddMapping("050000007e0500001720000001000000,Nintendo Switch Online SNES Controller,a:b0,b:b1,back:b8,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,dpup:h0.1,leftshoulder:b4,lefttrigger:b6,rightshoulder:b5,righttrigger:b7,start:b9,x:b3,y:b2,platform:webOS,");
    SDL_GameControllerAddMapping("00000000534e455320436f6e74726f00,Nintendo Switch Online SNES Controller,a:b0,b:b1,back:b8,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,dpup:h0.1,leftshoulder:b4,lefttrigger:b6,rightshoulder:b5,righttrigger:b7,start:b9,x:b3,y:b2,platform:webOS,");
}

int webos_controller_is_snes(SDL_GameController *pad)
{
    if (!pad) return 0;
    SDL_Joystick *joy = SDL_GameControllerGetJoystick(pad);
    char guid[33];
    SDL_JoystickGetGUIDString(SDL_JoystickGetGUID(joy), guid, sizeof(guid));
    const char *name = SDL_JoystickName(joy);
    const char *mapped = SDL_GameControllerName(pad);
    int snes = (SDL_JoystickGetVendor(joy) == 0x057e &&
                SDL_JoystickGetProduct(joy) == 0x2017) ||
        !strcmp(guid, "00000000534e455320436f6e74726f00") ||
        (name && !strcmp(name, "SNES Controller")) ||
        (mapped && !strcmp(mapped, "Nintendo Switch Online SNES Controller"));
    return snes;
}


static int xbox_name(const char *name)
{
    return name && (!strncasecmp(name, "Xbox", 4) ||
                    !strncasecmp(name, "X-Box", 5) ||
                    !strncasecmp(name, "Microsoft Xbox", 14) ||
                    !strncasecmp(name, "Microsoft X-Box", 15));
}

int webos_controller_is_xbox(SDL_GameController *pad)
{
    if (!pad || webos_controller_is_snes(pad)) return 0;
    SDL_GameControllerType type = SDL_GameControllerGetType(pad);
    SDL_Joystick *joy = SDL_GameControllerGetJoystick(pad);
    return type == SDL_CONTROLLER_TYPE_XBOX360 ||
           type == SDL_CONTROLLER_TYPE_XBOXONE ||
           xbox_name(SDL_GameControllerName(pad)) ||
           xbox_name(SDL_JoystickName(joy));
}

/* Read the Phys address for the exact joystick handler and Nintendo VID/PID.
 * Never use Uniq: some webOS Bluetooth stacks reverse its bytes. */
static int valid_mac(const char *s)
{
    if (strlen(s) != 17) return 0;
    for (int i = 0; i < 17; ++i)
        if (i % 3 == 2 ? s[i] != ':' : !isxdigit((unsigned char)s[i])) return 0;
    return 1;
}

static int find_address(FILE *f, const char *path, char out[18])
{
    if (!path || strncmp(path, "/dev/input/", 11)) return 0;
    const char *handler = path + 11;
    const char *digits = !strncmp(handler, "js", 2) ? handler+2 :
                         !strncmp(handler, "event", 5) ? handler+5 : "";
    if (!*digits || strspn(digits, "0123456789") != strlen(digits)) return 0;
    int id = 0, match = 0;
    char line[1024], mac[18] = "";
    out[0] = 0;
    for (;;) {
        int eof = !fgets(line, sizeof(line), f);
        if (eof || line[0] == '\n' || line[0] == '\r') {
            if (id && match && valid_mac(mac)) {
                if (*out && strcmp(out, mac)) return 0;
                strcpy(out, mac);
            }
            if (eof) break;
            id = match = 0;
            mac[0] = 0;
        } else if (!strncmp(line, "I: ", 3)) {
            unsigned bus, vendor, product;
            id = sscanf(line, "I: Bus=%x Vendor=%x Product=%x", &bus, &vendor, &product) == 3 &&
                 bus == 5 && vendor == 0x057e && product == 0x2017;
        } else if (!strncmp(line, "P: Phys=", 8)) {
            line[strcspn(line, "\r\n")] = 0;
            if (valid_mac(line+8)) {
                for (int i = 0; i < 17; ++i) mac[i] = (char)tolower((unsigned char)line[i+8]);
                mac[17] = 0;
            }
        } else if (!strncmp(line, "H: Handlers=", 12)) {
            char *save = NULL;
            for (char *token = strtok_r(line+12, " \t\r\n", &save); token;
                 token = strtok_r(NULL, " \t\r\n", &save))
                if (!strcmp(token, handler)) match = 1;
        }
    }
    return valid_mac(out);
}

static void player_payload(char payload[256], const char *mac, unsigned seq)
{
    unsigned char report[49] = {0};
    report[0] = 1;
    report[1] = seq & 15;
    report[3] = report[7] = 1;
    report[4] = report[5] = report[8] = report[9] = 64;
    report[10] = 0x30;
    report[11] = 1; /* player one */
    size_t off = (size_t)snprintf(payload, 256, "{\"address\":\"%s\",\"reportData\":[", mac);
    for (size_t i = 0; i < sizeof(report); ++i)
        off += (size_t)snprintf(payload+off, 256-off, "%s%u", i ? "," : "", (unsigned)report[i]);
    snprintf(payload+off, 256-off, "]}");
}

static void reap_led(void)
{
    if (led_pid <= 0) return;
    int status;
    pid_t rc = waitpid(led_pid, &status, WNOHANG);
    if (rc == led_pid || (rc < 0 && errno == ECHILD)) led_pid = -1;
    else if (SDL_TICKS_PASSED(SDL_GetTicks(), led_deadline)) kill(led_pid, SIGKILL);
}

void webos_controller_led(SDL_GameController *pad)
{
    static Uint32 next;
    Uint32 now = SDL_GetTicks();
    if (next && !SDL_TICKS_PASSED(now, next)) return;
    next = now + 250;
    reap_led();
    if (!pad || !SDL_GameControllerGetAttached(pad) || !webos_controller_is_snes(pad)) {
        led_instance = -1;
        return;
    }
    SDL_JoystickID instance = SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(pad));
    if (instance < 0 || instance == led_instance || led_pid > 0) return;
    static char command[] = "/usr/bin/luna-send-pub";
    if (access(command, X_OK)) return;
    FILE *f = fopen("/proc/bus/input/devices", "r");
    if (!f) return;
    char mac[18];
    int ok = find_address(f, SDL_GameControllerPath(pad), mac);
    fclose(f);
    if (!ok) return;
    char payload[256];
    player_payload(payload, mac, sequence++);
    /* Best effort only. Never invoke a shell or wait for Luna in the game loop. */
    char *args[] = {command, "-n", "1", "-w", "800",
        "luna://com.webos.service.bluetooth2/hid/internal/sendData", payload, NULL};
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions)) return;
    int rc = posix_spawn_file_actions_addopen(&actions, STDIN_FILENO, "/dev/null", O_RDONLY, 0);
    if (!rc) rc = posix_spawn_file_actions_addopen(&actions, STDOUT_FILENO, "/dev/null", O_WRONLY, 0);
    if (!rc) rc = posix_spawn_file_actions_addopen(&actions, STDERR_FILENO, "/dev/null", O_WRONLY, 0);
    pid_t pid;
    if (!rc) rc = posix_spawn(&pid, command, &actions, NULL, args, environ);
    posix_spawn_file_actions_destroy(&actions);
    led_instance = instance;
    if (!rc) {
        led_pid = pid;
        led_deadline = now + 1500;
        fprintf(stderr, "webOS SNES: requested player 1 LED\n");
    } else fprintf(stderr, "webOS SNES: LED request failed (%d)\n", rc);
}

void webos_controller_stop(void)
{
    if (led_pid > 0) {
        int status;
        kill(led_pid, SIGKILL);
        while (waitpid(led_pid, &status, 0) < 0 && errno == EINTR) {}
        led_pid = -1;
    }
    led_instance = -1;
}
