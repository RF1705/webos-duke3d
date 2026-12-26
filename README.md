# Duke Nukem 3D for LG webOS (NNBuild)

Native webOS port of [NNBuild](https://github.com/aabluedragon/nnbuild) for LG TVs, with single player and online multiplayer in one app. NNBuild is a fork of NetDuke32, which comes from EDuke32. The OpenGL renderer (Polymost) runs through [GL4ES](https://github.com/ptitSeb/gl4es) on GLES2. This repository contains platform integration and build tooling only; no commercial game data is included.

Earlier ports: [EDuke32](EDUKE32.md) and [JFDuke3D](JFDUKE3D.md).

## Status

Based on NNBuild 1.0.89. Tested on one rooted LG TV (OLED B1, MediaTek) in 1920 × 1080: picture, game controller and an online match on a public server work. The match ran at 40 to 52 fps. The menus are slower, at about 26 to 44 fps. Other TV models and developer-mode installs still need testing.

Compared to EDuke32:

- 57 of the 512 script command names of the EDuke32 port are missing, so newer mods may not run
- saved games of EDuke32 cannot be loaded

## Download

Download the IPK from [Releases](https://github.com/RF1705/webos-duke3d/releases). Newer builds are attached to the runs of [Build NNBuild webOS IPK](https://github.com/RF1705/webos-duke3d/actions/workflows/nnbuild.yml) (a GitHub login is required to download them).

## Installation

1. Install the IPK with webOS Device Manager or `ares-install --device <device> <file.ipk>`. The app ID is `com.rf1705.nnbuild`.
2. On the TV, create `/media/developer/duke3d` and copy your own original `duke3d.grp` (or `DUKE3D.GRP`) into it. The EDuke32 and JFDuke3D ports use the same directory.
3. Launch the app. Settings, saved games and logs are kept in `/media/developer/nnbuild-state`.

To keep the game data somewhere else, for example on a mounted NAS, put its absolute directory path on the first line of `/media/developer/duke3d/data-directory.txt`.

You need a copy of Duke Nukem 3D, for example the Atomic Edition. No game data or high-resolution texture packs are included.

## Multiplayer

All players need the same NNBuild version (1.0.89) and the same game data; players on a PC can use the regular NNBuild. "JOIN GAME" lists the public matches, "HOST GAME" opens one for four players on UDP port 23513. A match from the TV has not been hosted yet, only joined.

## Controller

| Control | Action |
| --- | --- |
| Left stick | Move and strafe |
| Right stick | Turn and look up/down |
| RT / LT | Fire / run |
| A / B | Jump / center view |
| X / Y | Open / quick kick |
| LB / RB | Previous / next weapon |
| Left stick click | Toggle autorun |
| Right stick click | Toggle crouch |
| D-pad up/down | Use inventory / medkit |
| D-pad left/right | Select inventory item |
| View | Map |

Everything can be changed in the controller menu. In the menus, the D-pad or left stick moves, A confirms, B goes back; Start opens the menu.

## Menu language

The menu follows the TV's language: German on German TVs, English otherwise. To override this, create `language.txt` in the state directory with `de`, `en` or `auto` on the first line. The game's fonts have no umlauts, so German uses ae/oe/ue. Episode and skill names and in-game messages stay in English.

## Build

Run the workflow above, or use a Linux x86_64 host with Git, GCC/G++, Make, CMake, Python 3, Node.js and the webOS CLI:

```sh
npm install -g @webos-tools/cli
bash scripts/build-nnbuild.sh
```

The build pins the NNBuild and GL4ES revisions, applies `patches/nnbuild-webos.patch`, and also produces the corresponding source archive. [NNBUILD.md](NNBUILD.md) describes the changes.

## License

This project's build and launcher code is MIT-licensed. Upstream components keep their own licenses (including the Duke3D GPL and the Build engine license), which are included in the package. Original game data, trademarks and artwork are not included; the app icon is an original drawing. This is an unofficial community project.
