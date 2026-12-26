/* Native webOS UI language selection and original translations of generic menu labels. */
#define _POSIX_C_SOURCE 200809L
#include <SDL.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;
static int language = -1; /* uninitialised, English, German */

static int is_german(const char *locale)
{
    return locale && (locale[0]=='d' || locale[0]=='D') &&
        (locale[1]=='e' || locale[1]=='E') &&
        (!locale[2] || locale[2]=='-' || locale[2]=='_' || locale[2]=='.' || locale[2]=='@');
}

static int ui_locale(const char *json, char out[32])
{
    if (!strstr(json, "\"localeInfo\"") || !strstr(json, "\"locales\"")) return 0;
    const char *p = strstr(json, "\"UI\"");
    if (!p) return 0;
    p += 4;
    while (isspace((unsigned char)*p)) ++p;
    if (*p++ != ':') return 0;
    while (isspace((unsigned char)*p)) ++p;
    if (*p++ != '"') return 0;
    char candidate[32];
    size_t i = 0;
    while (i < 31 && (isalnum((unsigned char)*p) || *p=='-' || *p=='_'))
        candidate[i++] = *p++;
    if (*p != '"' || i < 2) return 0;
    candidate[i] = 0;
    memcpy(out, candidate, i+1);
    return 1;
}

static int native_locale(char out[32])
{
    /* The public webOS settings API returns localeInfo.locales.UI. Bound the
     * request ourselves in case a service fails to reply or the CLI stalls. */
    char exe[] = "/usr/bin/luna-send-pub";
    char *args[] = {exe, "-n", "1", "-w", "800",
        "luna://com.webos.settingsservice/getSystemSettings",
        "{\"keys\":[\"localeInfo\"]}", NULL};
    int fd[2];
    if (pipe(fd)) return 0;
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions)) { close(fd[0]); close(fd[1]); return 0; }
    int rc = posix_spawn_file_actions_addclose(&actions, fd[0]);
    if (!rc) rc = posix_spawn_file_actions_adddup2(&actions, fd[1], STDOUT_FILENO);
    if (!rc) rc = posix_spawn_file_actions_addclose(&actions, fd[1]);
    if (!rc) rc = posix_spawn_file_actions_addopen(&actions, STDERR_FILENO, "/dev/null", O_WRONLY, 0);
    pid_t pid;
    if (!rc) rc = posix_spawn(&pid, exe, &actions, NULL, args, environ);
    posix_spawn_file_actions_destroy(&actions);
    close(fd[1]);
    if (rc) { close(fd[0]); return 0; }

    char buffer[8192];
    size_t used = 0;
    Uint32 deadline = SDL_GetTicks() + 1200;
    while (used < sizeof(buffer)-1) {
        Uint32 now = SDL_GetTicks();
        if (SDL_TICKS_PASSED(now, deadline)) break;
        struct pollfd pfd = {fd[0], POLLIN, 0};
        rc = poll(&pfd, 1, (int)(deadline-now));
        if (rc < 0 && errno == EINTR) continue;
        if (rc <= 0) break;
        ssize_t n = read(fd[0], buffer+used, sizeof(buffer)-1-used);
        if (n <= 0) break;
        used += (size_t)n;
    }
    close(fd[0]);
    int status;
    pid_t ended;
    do { ended = waitpid(pid, &status, WNOHANG); } while (ended < 0 && errno == EINTR);
    if (ended == 0) {
        kill(pid, SIGKILL);
        while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
    }
    buffer[used] = 0;
    return ui_locale(buffer, out);
}

static void init_language(void)
{
    char locale[32] = "";
    const char *source = "webOS";
    const char *override = getenv("DUKE3D_LANGUAGE");
    if (override && *override) {
        snprintf(locale, sizeof(locale), "%s", override);
        source = "environment";
    } else {
        FILE *f = fopen("language.txt", "r");
        if (f) {
            if (fgets(locale, sizeof(locale), f)) locale[strcspn(locale, "\r\n")] = 0;
            fclose(f);
            if (*locale && strcmp(locale, "auto")) source = "language.txt";
            else locale[0] = 0;
        }
        if (!*locale && !native_locale(locale)) {
            SDL_Locale *locales = SDL_GetPreferredLocales();
            source = "SDL";
            if (locales && locales[0].language)
                snprintf(locale, sizeof(locale), "%s", locales[0].language);
            SDL_free(locales);
        }
    }
    language = is_german(locale);
    fprintf(stderr, "webOS UI locale: %s (%s); menu language=%s\n",
            *locale ? locale : "unknown", source, language ? "de" : "en");
}

static const struct { const char *en; const char *de; } labels[] = {
    {"NEW GAME", "NEUES SPIEL"},
    {"OPTIONS", "OPTIONEN"},
    {"LOAD GAME", "SPIEL LADEN"},
    {"SAVE GAME", "SPEICHERN"},
    {"HELP", "HILFE"},
    {" HELP", " HILFE"},
    {"HOW TO ORDER", "BESTELLEN"},
    {"CREDITS", "MITWIRKENDE"},
    {"PORT CREDITS", "PORT-TEAM"},
    {"QUIT", "BEENDEN"},
    {"QUIT GAME", "BEENDEN"},
    {"QUIT TO TITLE", "ZUM TITEL"},
    {"SELECT AN EPISODE", "EPISODE WAEHLEN"},
    {"SELECT SKILL", "SCHWIERIGKEIT"},
    {"USER MAP", "EIGENE KARTE"},
    {"USER MAPS", "EIGENE KARTEN"},
    {"SELECT A USER MAP", "KARTE WAEHLEN"},
    {"DIRECTORIES", "ORDNER"},
    {"MAP FILES", "KARTEN"},
    {"MAP ERROR", "KARTENFEHLER"},
    {"IS NOT COMPATIBLE", "IST NICHT KOMPATIBEL"},
    {"GAME OPTIONS", "SPIELOPTIONEN"},
    {"SOUND OPTIONS", "TON"},
    {"VIDEO SETTINGS", "GRAFIK"},
    {"INPUT SETTINGS", "STEUERUNG"},
    {"PARENTAL LOCK", "KINDERSCHUTZ"},
    {"KEYS SETUP", "TASTATUR"},
    {"MOUSE SETUP", "MAUS"},
    {"CONTROLLER SETUP", "CONTROLLER"},
    {"USE MODERN DEFAULTS", "MODERNE BELEGUNG"},
    {"USE CLASSIC DEFAULTS", "KLASSISCHE BELEGUNG"},
    {"Modern defaults applied", "Moderne Belegung aktiv"},
    {"Classic defaults applied", "Klassische Belegung aktiv"},
    {"RESOLUTION", "AUFLOESUNG"},
    {"VIDEO MODE", "VIDEOMODUS"},
    {"DISPLAY", "BILDSCHIRM"},
    {"WINDOWED", "FENSTER"},
    {"FULLSCREEN", "VOLLBILD"},
    {"APPLY CHANGES", "UEBERNEHMEN"},
    {"BRIGHTNESS", "HELLIGKEIT"},
    {"FILTERING", "FILTER"},
    {"SENSITIVITY", "EMPFINDLICHKEIT"},
    {"ADVANCED...", "ERWEITERT..."},
    {"ADVANCED MOUSE", "MAUS ERWEITERT"},
    {"CONTROLLER BUTTONS", "CONTROLLERTASTEN"},
    {"CONTROLLER AXES", "CONTROLLERACHSEN"},
    {"X-AXIS SCALE", "X-ACHSE"},
    {"Y-AXIS SCALE", "Y-ACHSE"},
    {"DIGITAL AXES ACTIONS", "DIGITALE ACHSEN"},
    {"UP:", "HOCH:"},
    {"DOWN:", "RUNTER:"},
    {"LEFT:", "LINKS:"},
    {"RIGHT:", "RECHTS:"},
    {"ANALOG X", "ANALOG X"},
    {"ANALOG Y", "ANALOG Y"},
    {"EDIT BUTTONS", "TASTEN BELEGEN"},
    {"EDIT AXES", "ACHSEN BELEGEN"},
    {"DEAD ZONES", "TOTZONEN"},
    {"CTLR. DEAD ZONES", "TOTZONEN"},
    {"SCALE", "SKALA"},
    {"NEXT...", "WEITER..."},
    {"SOUNDS", "TON"},
    {"SOUND", "TON"},
    {"SOUND VOLUME", "TONLAUTSTAERKE"},
    {"MUSIC", "MUSIK"},
    {"MUSIC VOLUME", "MUSIKLAUTSTAERKE"},
    {"DUKE TALK", "DUKES STIMME"},
    {"AMBIENCE", "UMGEBUNG"},
    {"FLIP STEREO", "STEREO TAUSCH"},
    {"ON", "AN"},
    {"OFF", "AUS"},
    {"On", "An"},
    {"Off", "Aus"},
    {"EMPTY", "LEER"},
    {"Empty", "Leer"},
    {"New", "Neu"},
    {"New+Empty", "Neu+Leer"},
    {"Shown", "Sichtbar"},
    {"Hidden", "Aus"},
    {"Held", "Halten"},
    {"Toggle", "Umschalten"},
    {"Classic", "Klassisch"},
    {"Modern", "Modern"},
    {"High", "Hoch"},
    {"Low", "Niedrig"},
    {"Yes", "Ja"},
    {"No", "Nein"},
    {"Crosshair", "Fadenkreuz"},
    {"Level stats", "Levelstatistik"},
    {"Status bar size", "Statusleiste"},
    {"Mouse aiming", "Mauszielen"},
    {"Invert mouse aim", "Maus umkehren"},
    {"Mouse aiming type", "Mauszielmodus"},
    {"Auto-aiming", "Zielhilfe"},
    {"Run key style", "Laufmodus"},
    {"Auto weapon switch", "Waffenwechsel"},
    {"Screen size", "Bildgroesse"},
    {"Detail", "Details"},
    {"Shadows", "Schatten"},
    {"Screen tilting", "Bildneigung"},
    {"Record demo", "Demo aufnehmen"},
    {"Show startup window", "Startfenster"},
    {"ADULT MODE", "ERWACHSENENMODUS"},
    {"ENTER PASSWORD", "PASSWORT EINGEBEN"},
    {"LOADING...", "LADE..."},
    {"PRESS ANY KEY...", "TASTE DRUECKEN..."},
    {"LOAD game:", "Spiel laden:"},
    {"LOAD last game:", "Letztes Spiel laden:"},
    {"ABORT this game?", "Spiel abbrechen?"},
    {"OVERWRITE previous SAVED game?", "Spielstand ueberschreiben?"},
    {"Are you sure you want to quit?", "Spiel wirklich beenden?"},
    {"Quit to Title?", "Zurueck zum Titel?"},
    {"UP/DOWN = SELECT ACTION", "HOCH/RUNTER = AKTION"},
    {"LEFT/RIGHT = SELECT LIST", "LINKS/RECHTS = LISTE"},
    {"ENTER = MODIFY   DELETE = CLEAR", "ENTER = AENDERN   DEL = LOESCHEN"},
    {"UP/DOWN = SELECT BUTTON", "HOCH/RUNTER = TASTE"},
    {"ENTER = MODIFY", "ENTER = AENDERN"},
    {"PRESS THE KEY TO ASSIGN AS", "TASTE DRUECKEN FUER"},
    {"PRESS \"ESCAPE\" TO CANCEL", "ESC = ABBRECHEN"},
    {"SELECT A FUNCTION TO ASSIGN", "FUNKTION AUSWAEHLEN"},
    {"GAME TYPE", "SPIELTYP"},
    {"MONSTERS", "MONSTER"},
    {"MARKERS", "MARKIERUNGEN"},
    {"FR. FIRE", "TEAMSCHADEN"},
    {"START GAME", "SPIEL STARTEN"},
    {"NONE", "KEINE"},
    {"COOPERATIVE PLAY", "KOOP-MODUS"},
#ifdef WEBOS_NNBUILD
#include "nnbuild-labels.h"
#endif
};

/* Used by EDuke32, which has its own label table. */
int webos_ui_german(void)
{
    if (language < 0) init_language();
    return language > 0;
}

const char *webos_tr(const char *text)
{
    if (!text) return text;
    if (language < 0) init_language();
    if (!language) return text;
    for (size_t i = 0; i < sizeof(labels)/sizeof(labels[0]); ++i)
        if (!strcmp(text, labels[i].en)) return labels[i].de;
    return text;
}
