# NNBuild for webOS (test version)

A test build of [NNBuild](https://github.com/aabluedragon/nnbuild) 1.0.89, a
NetDuke32 fork, for LG webOS TVs. It has single player and online multiplayer
in one program. EDuke32 stays the released port ([EDUKE32.md](EDUKE32.md)).

## Install and data

The package `com.rf1705.nnbuild` installs next to EDuke32. It reads the same
game data: `duke3d.grp` in `/media/developer/duke3d`, or in the directory named
in `/media/developer/duke3d/data-directory.txt`. No game data is included.
Settings, saved games and logs are in `/media/developer/nnbuild-state`. Saved
games of EDuke32 do not work here, and the other way round.

## Differences from upstream

`patches/nnbuild-webos.patch`, everything under `WEBOS_PORT`:

- OpenGL ES 2 through GL4ES, with the short fragment shader of the EDuke32 port
- 1920x1080 full screen
- the controller layout of the EDuke32 port (crouch toggle on the right stick);
  upstream's Duke game ignores the stick that looks around
- menus work with a controller: D-pad or left stick, A = Enter, B = Escape,
  Start = menu
- the TV's keyboard opens for names and addresses; a saved game without a name
  gets that of the level
- German menus when the TV is set to German (`language.txt` in the state
  directory with `de`, `en` or `auto` overrides this)

## Multiplayer

All players need NNBuild 1.0.89 and the same game data. "JOIN GAME" lists the
public matches, "HOST GAME" opens one on UDP port 23513. NNBuild starts itself
again (same process, `execv`) to join, host or leave a match.

## Build

`bash scripts/build-nnbuild.sh` writes the IPK and the corresponding source to
`dist-nnbuild/`.
