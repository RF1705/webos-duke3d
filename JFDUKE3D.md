# JFDuke3D for LG webOS

Experimental native webOS packaging for the existing [JFDuke3D](https://github.com/jonof/jfduke3d) source port. This repository contains platform integration and build tooling only; no commercial game data is included.

## Status

Native startup, picture, audio, LG remote Back navigation and the Nintendo Switch Online SNES controller (including its player LED) have been tested on a rooted LG TV. Compatibility with other TV models, Xbox controller hardware and developer-mode installs remains to be verified.

## Build

Run the **Build webOS IPK** GitHub Actions workflow or use a Linux x86_64 host with Git, GCC/G++, Make, ImageMagick, Python 3, Node.js and the webOS CLI installed:

```sh
npm install -g @webos-tools/cli
bash scripts/build.sh
```

The build pins the upstream source revision, uses its recorded submodules, downloads the webOS SDK and SDL2, disables x86 assembly and GTK, and targets GLES2. A single GLES2/Polymost IPK is built; upstream software-rendering fallback remains available at runtime.

## Releases

Run **Release webOS IPK** in GitHub Actions on `main`, or push a Git tag matching the version in `package/appinfo.json` (for example `v0.2.0`). The workflow builds and tests the same ARM/GLES2 package as CI, verifies the checksums, and publishes the IPK, corresponding source archive, upstream submodule revisions and SHA256SUMS to [GitHub Releases](https://github.com/RF1705/webos-duke3d/releases). The manual workflow can mark a release as a prerelease.

Bump the package version before every new release. Existing release tags and assets are not overwritten. No commercial GRP data is bundled.

## Where to get the game data

This app does **not** include any game data. If you do not already own a compatible copy, you can obtain [Duke Nukem 3D: 20th Anniversary World Tour on Steam](https://store.steampowered.com/app/434050/). JFDuke3D supports the four classic episodes from that edition; its additional fifth episode is not supported.

Previously purchased copies of Duke Nukem 3D: Atomic Edition (including GOG) and Megaton Edition are also supported by upstream. See the [JFDuke3D game data compatibility list](https://jonof.id.au/jfduke3d/) for further editions, including the free shareware release. Compatibility on webOS still needs device testing.

## First device test

1. Download the IPK from a run of [Build webOS IPK](https://github.com/RF1705/webos-duke3d/actions/workflows/build.yml) (GitHub login required) or build it yourself, and install it with webOS Device Manager or `ares-install --device <device> <file.ipk>`.
2. On the TV, create `/media/developer/duke3d` and copy your own original `DUKE3D.GRP` (or `duke3d.grp`) into it.
3. Launch the app. The build requests 1920 × 1080 by default; the actual fullscreen surface depends on the TV. Existing game settings take precedence. For diagnostics, inspect `/media/developer/duke3d/launcher.log` and `duke3d.log`, or `/media/developer/duke3d-state/` if the original data directory is not writable.
4. To keep the game data on a mounted NAS, put its **absolute directory path** on the first line of `/media/developer/duke3d/data-directory.txt`. The state directory remains the working directory for settings and saves.

The first milestone is native startup, picture, audio effects and input. MIDI music, Xbox input, suspend/resume and old firmware support still need device tests and potentially further work. Rooted TV installation is the first test target; developer-mode support is unverified.

If you copy the GRP over SSH as root, keep the data readable by the native app. If the original directory is not writable, the app uses `/media/developer/duke3d-state` for settings and logs, without changing file ownership. Do not run the app as root for normal use. The main executable is `duke3d` and initializes the platform in-process before SDL starts.

## Nintendo Switch Online SNES controller

Connect the Bluetooth SNES controller before opening the app. The port includes the two SDL mappings and classic Linux joystick workaround used in SonicWebMania. The first detected SNES controller receives a one-time joystick preset (saved in the game's config; later user remappings are preserved).

| SDL button | Action |
| --- | --- |
| D-pad | Move forward/back and turn |
| A / B | Fire / jump (confirm / cancel in menus) |
| X / Y | Open / crouch |
| L / R | Strafe left / right |
| ZL / ZR | Previous / next weapon |
| Select / Start | Map / menu |

Player 1 LED is requested through the public Luna Bluetooth HID API, only for a matching Nintendo Bluetooth input device. On affected LG MediaTek firmware, the separate Bluetooth HID compatibility fix may still be necessary. LED failure does not block input. The controller bindings and player-1 LED have been verified on a rooted LG TV. Other firmware versions may behave differently.

## Xbox controller

Xbox One / Series and other SDL-recognized Xbox controllers receive a twin-stick gameplay preset. Pair the controller with webOS and connect the desired controller before opening the app (the engine uses the first usable gamepad). The Xbox bindings and axis settings are saved separately in `[Controls Xbox]`; the existing SNES bindings remain in `[Controls]`.

| Control | Action |
| --- | --- |
| Left stick | Move and strafe |
| Right stick | Turn and look up/down |
| RT / LT | Fire / run |
| A / B | Jump / crouch (confirm / cancel in menus) |
| X / Y | Open / quick kick |
| LB / RB | Previous / next weapon |
| Left / right stick click | Toggle autorun / center view |
| D-pad up/down | Use inventory / medkit |
| D-pad left/right | Select inventory item |
| View / Menu | Map / menu |

The SDL webOS input layer handles the physical Xbox device mapping; no Nintendo HID LED report is sent to Xbox controllers. Xbox hardware testing is still pending.

## Menu language

The port reads webOS's UI locale from the public system settings API on first menu use, with SDL's preferred locale as a fallback. German TVs use German generic menu labels; English and other locales use English. To override it, create `language.txt` in the active state directory with `de`, `en` or `auto` on the first line, then restart. The bitmap font does not support umlauts, so German uses ae/oe/ue. Original episode/skill names, game dialogue, data and some specialised menus remain unchanged.

## License

This project's build/launcher code is MIT-licensed. Upstream components retain their own licenses (including the Duke3D GPL and the Build engine license); these are included with the package where applicable. The workflow also produces a corresponding upstream source archive. Original game data, trademarks and artwork are not included. This is an unofficial community project.
