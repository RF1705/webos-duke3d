# EDuke32 for LG webOS

Experimental native webOS port of [EDuke32](https://www.eduke32.com/) for LG TVs, based on the [EDuke32 Mobile fork](https://github.com/emileb/eduke32_mobile). The OpenGL renderer (Polymost) runs through [GL4ES](https://github.com/ptitSeb/gl4es) on GLES2. This repository contains platform integration and build tooling only; no commercial game data is included.

![EDuke32 running on an LG TV in 1920 × 1080](docs/screenshot.png)

This port was replaced by NNBuild, see [README.md](README.md). [EDuke32 v0.0.13](https://github.com/RF1705/webos-duke3d/releases/tag/eduke32-v0.0.13) stays available, for example for newer mods that NNBuild cannot run.

## Status

Tested on one rooted LG TV (OLED B1, MediaTek) in 1920 × 1080: picture, sound, game controller and saved games work. In the first level it runs at a median of about 48 fps. Other TV models and developer-mode installs still need testing. The Polymer renderer is disabled.

## Download

Download the IPK from the [v0.0.13 release](https://github.com/RF1705/webos-duke3d/releases/tag/eduke32-v0.0.13). The workflow [Build experimental EDuke32 webOS IPK](https://github.com/RF1705/webos-duke3d/actions/workflows/eduke32-experimental.yml) now only runs when started by hand.

## Installation

1. Install the IPK with webOS Device Manager or `ares-install --device <device> <file.ipk>`. The app ID is `com.rf1705.eduke32`, so it can be installed next to JFDuke3D.
2. On the TV, create `/media/developer/duke3d` and copy your own original `duke3d.grp` (or `DUKE3D.GRP`) into it. JFDuke3D uses the same directory.
3. Launch the app. Settings, saved games and logs are kept in `/media/developer/eduke3d-state`.

To keep the game data somewhere else, for example on a mounted NAS, put its absolute directory path on the first line of `/media/developer/duke3d/data-directory.txt`.

You need a copy of Duke Nukem 3D, for example the Atomic Edition. No game data or high-resolution texture packs are included.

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

Everything can be changed in the controller menu.

## Menu language

The menu follows the TV's language: German on German TVs, English otherwise. Another choice in the display settings is kept. To override the detection, create `language.txt` in the state directory with `de`, `en` or `auto` on the first line. The game's fonts have no umlauts, so German uses ae/oe/ue. Episode and skill names and in-game messages stay in English.

## Build

Run the workflow above, or use a Linux x86_64 host with Git, GCC/G++, Make, CMake, Python 3, Node.js and the webOS CLI:

```sh
npm install -g @webos-tools/cli
bash scripts/build-eduke.sh
```

The build pins the EDuke32 and GL4ES revisions, applies the checked webOS changes from `scripts/patch-eduke.py`, and also produces the corresponding source archive.

## License

This project's build and launcher code is MIT-licensed. Upstream components keep their own licenses (including the Duke3D GPL and the Build engine license), which are included in the package. Original game data, trademarks and artwork are not included; the app icon is an original drawing. The screenshot shows Duke Nukem 3D, whose artwork belongs to its respective owners. This is an unofficial community project.
