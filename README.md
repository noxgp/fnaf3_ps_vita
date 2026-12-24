# FNaF 3 for PS Vita

An unofficial PS Vita port of **Five Nights at Freddy's 3** (Android version 2.0.4).

It is not an emulator or a transpiler. It is a Clickteam Fusion runtime written from scratch in C++. It loads the original game data from the Android APK and runs the game's events, animations, movements and collisions the way the official runtime does. Rendering uses SDL2 on the Vita GPU, and audio goes through a custom mixer.

**This repository contains no game files.** You need your own legally obtained copy of the FNaF 3 Android APK.

## Features

- Full game: all nights, minigames, cutscenes, endings, Extras and Options
- Runs at 60 fps: stretched to the full Vita screen, or original 4:3 with borders (Options → Display Mode)
- Subtitles in all 11 languages, including Japanese, Korean and Chinese
- All Options work: display mode, perspective effect, controller size, subtitles
- **Extra Options** page (port-only settings): button mapping, camera arrows (map routes or number cycling), right-stick cursor, CRT filter for the minigames, menu sounds, title credit, loading icon
- **Pause menu** (START during a night or a minigame)
- **Every secret works on buttons**, so the good ending doesn't need the touch screen (see below)
- Touch controls and physical buttons
- Saves to `ux0:data/fnaf3/`

## Controls

| Where | Button | Action |
|---|---|---|
| Menus & Options | arrows | Move the selection square |
| Menus & Options | ✕ / ○ | Press / back (Exit) |
| Office | ← / → or L / R | Look left / right |
| Office | ○ | Open / close the camera monitor |
| Office | ✕ | Open / close the system restart panel |
| Office | □ | Mute the phone call |
| Cameras | arrows / left stick | Move to the nearest camera on the map in that direction |
| Cameras | ✕ | Play Audio (on the vent map: seal the selected vent) |
| Cameras | △ | Switch between camera map and vent map |
| Cameras | ○ | Close the monitor |
| System restart | ↑ / ↓ | Select audio devices / camera system / ventilation / reboot all |
| System restart | ✕ | Confirm |
| System restart | ○ | Close the panel |
| Minigames | arrows / left stick | Move |
| Minigames | ✕ / ○ | Action |
| Outside the office | right stick + R | Move a cursor, R taps where it points |
| Night or minigame | Start | Pause menu (Resume / Quit to menu) |
| Menus | Start | Back / Esc |

Everything else works with the touch screen, like on Android.

### Secrets (good ending) on buttons

The hidden minigames use the same combos as the console versions (v1.3), with □ in the place of Y and L / R in the place of ZL / ZR. □ is the "Secrets" action, which can be remapped.

| Secret | Where | Buttons |
|---|---|---|
| BB's Air Adventure | Cam 08 | □ |
| Mangle's Quest | Night 2, Cam 07 | Hold □, then press the diagonals ↖ ↙ ↗ ↘ |
| Chica's Party | Night 3, Cams 02 / 03 / 04 / 06 | Hold L + □ on each shadow cupcake |
| Stage01 | Night 4, office | Hold an arrow (none = 5) + □ for the keypad 1–9: code 3 9 5 2 4 8 |
| RWQFSFASXC | Night 5, office | Hold R (look right) + □ on the Shadow Bonnie plush |
| Happiest Day | Cam 03 | Hold R + □ |

While the phone call plays, □ in the office also mutes it.

These are the **Classic** controls. To change them, go to **Options → Extra Options → Button Mapping** (△ on the Options screen opens Extra Options). Switch the preset to **Custom**, select an action, press ✕, then press the new button (START clears it). △ resets to Classic. The mapping and the other Extra Options are saved to `ux0:data/fnaf3/controls.cfg`.

## Installation

> **No computer?** You can do everything with an Android phone: see [PHONE-INSTALL.md](PHONE-INSTALL.md).

You need a Vita with HENkaku/Ensō and VitaShell. You also need a PC with Python 3.8+.

1. **Get the APK.** Use the FNaF 3 Android APK version 2.0.4 from your own purchase.
2. **Build the game data on your PC.**
   ```
   pip install numpy pillow soundfile
   python tools/build_data.py fnaf3.apk
   ```
   This creates `fnaf3_data/game/` and takes a minute or two. The Releases page also has a ready-made converter (`FNaF3_Vita_DataTool`): put the APK next to it and run `convert.bat` (Windows) or `convert.sh`.
3. **Copy the data to the Vita.** Copy the `game` folder to `ux0:data/fnaf3/`, so you end up with `ux0:data/fnaf3/game/game.ccn`.
4. **Install the VPK.** Install `FNaF3_Vita.vpk` from the [Releases](../../releases) page with VitaShell.

If the game says *"Game data not found"*, check the folder path from step 3.

If it says *"images.pak is missing or incomplete"*, copy the `game` folder again. When reporting a bug, please attach `ux0:data/fnaf3/log.txt`.

**Optional: a single VPK.** If you'd rather install one file instead of copying a folder, run:
```
python tools/build_data.py fnaf3.apk --vpk FNaF3_Vita.vpk
```
This also writes `fnaf3_data/FNaF3_Vita_full.vpk` with the data inside. Keep it for yourself. Don't share it, because it contains the game's files.

## Known limitations

- **Vibration only works on PS TV** with a DualShock controller. The handheld Vita has no rumble motor.
- **Fonts are substituted.** The game's own fonts aren't in the APK, so text uses DejaVu Sans.
- **Touch on the panorama is not warped.** The office/camera perspective effect is drawn, but touch positions are not run through it, so taps near the screen edges can land slightly off.
- **Extras, Options and later nights have had less testing** than Nights 1–2.
- **The picture is wider than the original.** The game is 4:3 and is stretched to 16:9.

## Building from source

There are two targets. The **Vita build** needs [VitaSDK](https://vitasdk.org) and SDL2 for Vita with `patches/sdl2-vita-rgba4444.patch` applied (adds RGBA4444 textures, which halve texture memory). The **PC build** is a Linux SDL2 build used for testing and debugging.

```
make -f Makefile.vita        # build/fnaf3.vpk: engine + fonts, no game data
make                         # ./fnaf3: Linux test build (FNAF_DATA=fnaf3_data/game/)
```

`make -f Makefile.vita DATA=fnaf3_data/game` builds an all-in-one VPK for personal use.

The Linux build also runs headless for automated tests: `FNAF_HEADLESS=1 FNAF_SCRIPT=script.txt FNAF_RUNMS=30000 ./fnaf3`.

### Source layout

| Path | Contents |
|---|---|
| `src/ccn.cpp` | .ccn loader: frames, objects, events, image pack, sounds |
| `src/run.cpp` | Frames, objects, animations, movements, drawing, global objects |
| `src/run_ev.cpp` | Event engine: conditions, actions, expressions, object selection, fastloops |
| `src/ext.cpp` | Extensions: Kyso, Perspective, Ini, MultipleTouch, Layer, StringParser and others |
| `src/plat_sdl.cpp` | SDL2 backend: rendering, input mapping, audio mixer, fonts (Vita and Linux) |
| `patches/` | SDL2 Vita renderer patch for RGBA4444 textures |
| `tools/build_data.py` | APK → Vita data: scaled RGBA4444/RGB565 texture pack, OGG audio |
| `tools/dev/` | Analysis scripts: `evdump.py` dumps a frame's events in readable form |

### Third-party code

| Library | Used for | License |
|---|---|---|
| SDL2 | Rendering, input, audio output | zlib |
| stb_truetype, stb_vorbis, stb_image_write | Fonts, OGG audio, screenshots | Public domain / MIT |
| DejaVu Sans | Font | Free license, see `third/dejavu/LICENSE` |
| Noto Sans CJK (subset) | Japanese, Korean and Chinese subtitles | SIL OFL 1.1, see `third/noto/LICENSE` |

## Credits

- Port by **Nox**, developed with the help of Claude (Anthropic).
- *Five Nights at Freddy's 3* © Scott Cawthon. This is a non-commercial fan project, not affiliated with or endorsed by Scott Cawthon or Clickteam. Please buy the game.
