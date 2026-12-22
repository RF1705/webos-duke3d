# Experimental EDuke32 for webOS

This branch is a separate ARM native application, not an upgrade to JFDuke3D.
It uses the pinned EDuke32 Mobile fork with Polymost via GL4ES (GLES2).
Polymer is disabled. The initial workflow only uploads test artifacts; no release.

- App ID: `com.rf1705.eduke32`
- Existing original `DUKE3D.GRP` or `duke3d.grp`: `/media/developer/duke3d/`
- Independent configuration and log: `/media/developer/eduke3d-state/`
- Fullscreen desktop resolution; 1920x1080 fallback.
- Back maps to Escape. SNES SDL recognition and player index 0 are wired;
  exact gameplay mappings, Back pulse and LED behavior still need TV testing.

No game data or high-resolution texture packs are bundled. This is a first
cross-build experiment: neither GL4ES runtime compatibility nor frame rate
has been validated on LG hardware. Build with `bash scripts/build-eduke.sh`.
