# Installing with only a phone (no computer)

The game data has to be made from **your own copy** of the Android APK, but you don't need a Windows, Mac or Linux computer for it: an **Android phone** can do it with Termux. iPhone / iPad can't run the tool; there you need an Android phone or someone's computer for this one step.

> Tested on desktop systems; on phones it depends on your Android version and Termux packages. If a step fails, open an issue with the error message.

## 1. Install Termux

Install **Termux from F-Droid**: https://f-droid.org/packages/com.termux/ (the Play Store version is outdated and won't work).

Open it and run:

```
pkg update
termux-setup-storage
```

Allow the storage permission when asked. Your phone's Download folder is now `~/storage/downloads`.

## 2. Download the files

Into your phone's **Download** folder:

- the Android APK of the game, version **2.0.4** (your own copy)
- from this repo's [Releases](../../releases/latest): the latest `FNaF3_Vita_*.vpk` and the source code zip (**Source code (zip)**) — unzip it in Download

## 3. Make the game data

```
pkg install python python-numpy python-pillow ffmpeg
cd ~/storage/downloads/fnaf3_ps_vita-main/tools
python build_data.py ~/storage/downloads/YOUR_FNAF3.apk
```

When it says done you have `fnaf3_data/game/`.

## 4. Copy to the Vita over Wi-Fi (no USB / PC)

1. On the Vita, open **VitaShell** and press **SELECT** — it shows an address like `ftp://192.168.1.23:1337`.
2. On the phone use a file manager with FTP (e.g. **Material Files**, **CX File Explorer** → Network → FTP) and connect to that address (no user / password).
3. Copy the data folder: `fnaf3_data/game` into `ux0:data/fnaf3/` → you end up with `ux0:data/fnaf3/game/game.ccn`.
4. Copy the release **.vpk** anywhere (e.g. `ux0:downloads/`), then on the Vita open it in VitaShell and install it.

Start the game from the LiveArea. 

Don't share the data folder you made — it contains the game's files.
