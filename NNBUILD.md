# NNBuild for webOS: changes

The port builds [NNBuild](https://github.com/aabluedragon/nnbuild) 1.0.89.
Installation, controls and test status are in [README.md](README.md).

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

## Restart for matches

NNBuild starts itself again (same process, `execv`) to join, host or leave a
match. `src/nnbuild-launcher.c` keeps the options and the log in that case.

## Build

`bash scripts/build-nnbuild.sh` writes the IPK and the corresponding source to
`dist-nnbuild/`.
