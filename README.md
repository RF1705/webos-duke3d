# Duke Nukem 3D for LG webOS (NNBuild)

[![CI](https://github.com/RF1705/webos-duke3d/actions/workflows/nnbuild.yml/badge.svg?branch=main)](https://github.com/RF1705/webos-duke3d/actions/workflows/nnbuild.yml)
[![Latest release](https://img.shields.io/github/v/release/RF1705/webos-duke3d?label=latest%20release)](https://github.com/RF1705/webos-duke3d/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/RF1705/webos-duke3d/total?label=downloads)](https://github.com/RF1705/webos-duke3d/releases)

Native webOS port of [NNBuild](https://github.com/aabluedragon/nnbuild) for LG TVs, with single player and online multiplayer in one app. NNBuild is a fork of NetDuke32, which comes from EDuke32. The OpenGL renderer (Polymost) runs through [GL4ES](https://github.com/ptitSeb/gl4es) on GLES2. This repository contains platform integration and build tooling only; no commercial game data is included.

## Screenshots

![Hollywood Holocaust opening rooftop on LG webOS](docs/screenshots/hollywood-holocaust.webp)

| Outside the cinema | Main menu in German |
| --- | --- |
| ![Cinema entrance](docs/screenshots/cinema.webp) | ![German main menu](docs/screenshots/main-menu.webp) |

## Status

The latest release badge above shows the current webOS build. Its version matches the NNBuild version used for multiplayer.

Tests on a rooted LG OLED B1 (MediaTek) with NNBuild 1.0.89 confirmed 1920 × 1080 video output, controller support and online play on a public server. The match ran at 40 to 52 fps. The menus are slower, at about 26 to 44 fps. Other TV models and developer-mode installs still need testing.

NNBuild lacks some newer script commands, so newer mods may not run.

## Download

Download the IPK from the [latest stable release](https://github.com/RF1705/webos-duke3d/releases/latest). Newer builds are attached to the runs of [Build NNBuild webOS IPK](https://github.com/RF1705/webos-duke3d/actions/workflows/nnbuild.yml) (a GitHub login is required to download them).

## Installation

1. Install the IPK with webOS Device Manager or `ares-install --device <device> <file.ipk>`. The app ID is `com.duke3d.nnbuild`.
2. Open NNBuild. Use Left/Right to select TV, USB or NAS. With an existing game, press Down within six seconds to stay on the setup screen.
3. Put your original `duke3d.grp` or `DUKE3D.GRP` directly in the selected drive's `duke3d` folder. Alternatively open the displayed HTTP address on a PC, enter the session PIN, select the drive and upload the file. Use only a trusted LAN. Traffic is unencrypted. The server closes when you leave setup.
4. Choose **Use for game** in the browser or select the drive on TV. Press OK on the TV to play. The selection is saved. Settings, saves and logs stay in `/media/developer/nnbuild-state`.

The TV folder is `/media/developer/duke3d`. USB partitions must be visible under `/tmp/usb/<device>/<partition>`. For [Network Storage](https://github.com/RF1705/webos-network-storage), add `com.duke3d.nnbuild` to the profile's application IDs on a rooted TV and connect it. The launcher checks `/media/developer/network-storage/<mount-name>`. Read-only folders support playing, downloading and copying out. Refresh the browser after changing mounts.

Uploads stream to a temporary file on the destination. Rename or delete existing files before uploading replacements. **Copy** copies one file into the same relative folder on another drive. Only empty directories can be deleted. Hidden files and the legacy directory override are excluded. The optional custom path below is only available on the TV.

To keep the game data somewhere else, for example on a mounted NAS, put its absolute directory path on the first line of `/media/developer/duke3d/data-directory.txt`.

You need a copy of Duke Nukem 3D, for example the Atomic Edition. No game data or high-resolution texture packs are included.

## Multiplayer

All players need the same NNBuild version and the same game data. PC players can use the regular NNBuild release matching the version installed on the TV. "JOIN GAME" lists the public matches, "HOST GAME" opens one for four players on UDP port 23513. A match from the TV has not been hosted yet, only joined.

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

The build pins the NNBuild and GL4ES revisions, applies `patches/nnbuild-webos.patch`, and uploads only the IPK to GitHub Actions. [NNBUILD.md](NNBUILD.md) describes the changes.

## Automatic upstream builds

A Cloudflare Worker triggers the release check via `workflow_dispatch` on `main` with `publish_latest=true`. GitHub Actions builds the newest stable NNBuild version above existing webOS tags and releases. After a successful build, GitHub verifies the upstream revision, package metadata and checksums and publishes the IPK, manifest and SHA256SUMS. To run the same release check manually, select `main` and enable `publish_latest` in the workflow. Pushes and manual runs without this option build the pinned version only. The IPK records dependency revisions in `licenses/SOURCES.txt`.

## Homebrew Channel releases

The release workflow reads the packaged app metadata, generates `manifest.json` and `SHA256SUMS`, and publishes both alongside the unchanged IPK under `nnbuild-v<version>`. The generated manifest points to that specific tag. The catalog URL is `https://github.com/RF1705/webos-duke3d/releases/latest/download/manifest.json`.

## License

This project's build and launcher code is MIT-licensed. Upstream components keep their own licenses (including the Duke3D GPL and the Build engine license), which are included in the package. Original game data, trademarks and artwork are not included; the app icon is an original drawing. This is an unofficial community project.
