#!/usr/bin/env python3
"""Build the FNaF 3 PS Vita game data from your own Android APK (version 2.0.4).

usage:
    python tools/build_data.py fnaf3.apk [--out fnaf3_data] [--vpk FNaF3_Vita.vpk]

Writes <out>/game/ with:
    game.ccn      the game's application.ccn without its image bank
    images.pak    all images, pre-scaled to the Vita screen, in GPU texture formats
    snd/sNNNN.ogg all sounds as Ogg Vorbis (WAV is encoded with soundfile, or ffmpeg if soundfile isn't installed)

With --vpk, also writes <out>/FNaF3_Vita_full.vpk: the given VPK with the data inside
(installed to app0:data/). Keep that file for yourself: it contains the game's files.
"""
import argparse, io, json, os, struct, subprocess, sys, tempfile, zipfile
from multiprocessing import Pool

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgdec import decode, iter_images   # noqa: E402
from ccn import read_ois                  # noqa: E402

SX, SY = 960 / 1024, 544 / 768   # images are stored at exactly the Vita's screen scale
KYSO = set()                     # jumpscare frames: stored at half that size


def chunks(d):
    p = 16
    while p + 8 <= len(d):
        cid, fl, sz = struct.unpack_from('<HHI', d, p)
        yield cid, p, sz
        p += 8 + sz
        if cid == 0x7F7F:
            break


def kyso_images(d, oi_pos):
    hs = set()
    for o in read_ois(d, oi_pos).values():
        if o['type'] != 44:
            continue
        ed = o['oc'].get('extdata', b'')
        if len(ed) < 26:
            continue
        p = 24
        n = struct.unpack_from('<h', ed, p)[0]
        p += 2
        for i in range(n):
            hs.add(struct.unpack_from('<h', ed, p + 2 * i)[0])
    return hs


def to_ogg(src, dst):
    """OGG files are copied as they are; WAV is encoded to Ogg Vorbis with soundfile (or ffmpeg if soundfile is missing)."""
    if src.endswith('.ogg'):
        with open(src, 'rb') as f, open(dst, 'wb') as g:
            g.write(f.read())
        return
    try:
        import soundfile as sf
        data, rate = sf.read(src, always_2d=True)
        sf.write(dst, data, rate, format='OGG', subtype='VORBIS')
    except ImportError:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-c:a', 'libvorbis', '-q:a', '4', dst], check=True)


def align8(x):
    return (x + 7) & ~7


def conv(item):
    h, hdr, data, kyso = item
    fmt, _, w, hh, hx, hy, ax, ay = hdr
    a = decode(fmt, w, hh, data)
    has_alpha = fmt in (0, 1, 2) and bool((a[:, :, 3] < 255).any())
    k = 0.5 if kyso else 1.0
    tw = max(1, round(w * SX * k))
    th = max(1, round(hh * SY * k))
    if (tw, th) != (w, hh):
        im = Image.fromarray(a, 'RGBA')
        if has_alpha:
            im = im.convert('RGBa').resize((tw, th), Image.LANCZOS).convert('RGBA')
        else:
            im = im.resize((tw, th), Image.LANCZOS)
        a = np.asarray(im)
    stride = align8(tw)
    if not has_alpha:                       # RGB565
        tf = 3
        v = ((a[:, :, 0].astype(np.uint16) >> 3) << 11) | ((a[:, :, 1].astype(np.uint16) >> 2) << 5) | (a[:, :, 2].astype(np.uint16) >> 3)
        buf = np.zeros((th, stride), np.uint16)
        buf[:, :tw] = v
        blob = buf.astype('<u2').tobytes()
    elif fmt == 0:                          # RGBA8888
        tf = 1
        buf = np.zeros((th, stride, 4), np.uint8)
        buf[:, :tw] = a
        blob = buf.tobytes()
    else:                                   # RGBA4444
        tf = 2
        q = (a.astype(np.uint16) * 15 + 127) // 255
        v = (q[:, :, 0] << 12) | (q[:, :, 1] << 8) | (q[:, :, 2] << 4) | q[:, :, 3]
        buf = np.zeros((th, stride), np.uint16)
        buf[:, :tw] = v
        blob = buf.astype('<u2').tobytes()
    return h, (tf, tw, th, w, hh, hx, hy, ax, ay, len(blob)), blob


def build_pak(d, img_pos, kyso, out):
    nslots = struct.unpack_from('<H', d, img_pos)[0]
    items = [(h, hdr, data, h in kyso) for h, hdr, data in iter_images(d, img_pos)]
    with Pool() as p:
        res = p.map(conv, items, chunksize=8)
    entries = {h: e for h, e, b in res}
    n = max(nslots, max(entries) + 1)
    with open(out, 'wb') as f:
        f.write(b'F3PK' + struct.pack('<I', n))
        off = 8 + n * 28
        offs = {}
        for h, e, b in res:
            offs[h] = off
            off += len(b)
        for i in range(n):
            if i in entries:
                tf, tw, th, w, hh, hx, hy, ax, ay, sz = entries[i]
                f.write(struct.pack('<IIHHHHHhhhhH', offs[i], sz, tf, tw, th, w, hh, hx, hy, ax, ay, 0))
            else:
                f.write(bytes(28))
        for h, e, b in res:
            f.write(b)
    return len(entries), off


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('apk')
    ap.add_argument('--out', default='fnaf3_data')
    ap.add_argument('--vpk', help='engine VPK to combine with the data into an all-in-one VPK')
    args = ap.parse_args()

    z = zipfile.ZipFile(args.apk)
    d = z.read('res/raw/application.ccn')
    game = os.path.join(args.out, 'game')
    os.makedirs(os.path.join(game, 'snd'), exist_ok=True)

    oi_pos = img_pos = None
    for cid, p, sz in chunks(d):
        if cid == 0x2229:
            oi_pos = p + 8
        if cid == 0x6666:
            img_pos = p + 8
    if oi_pos is None or img_pos is None:
        sys.exit('application.ccn has an unexpected layout: is this the FNaF 3 Android APK 2.0.4?')

    print('images...')
    kyso = kyso_images(d, oi_pos)
    n, size = build_pak(d, img_pos, kyso, os.path.join(game, 'images.pak'))
    print('  %d images, %.0f MB' % (n, size / 1e6))

    print('game.ccn...')
    out = bytearray(d[:16])
    for cid, p, sz in chunks(d):
        if cid != 0x6666:
            out += d[p:p + 8 + sz]
    with open(os.path.join(game, 'game.ccn'), 'wb') as f:
        f.write(out)

    print('sounds...')
    names = sorted(x for x in z.namelist() if x.startswith('res/raw/s') and x[-4:] in ('.wav', '.ogg'))
    with tempfile.TemporaryDirectory() as tmp:
        for nm in names:
            base = os.path.basename(nm)[:-4]
            src = os.path.join(tmp, os.path.basename(nm))
            with open(src, 'wb') as f:
                f.write(z.read(nm))
            dst = os.path.join(game, 'snd', base + '.ogg')
            to_ogg(src, dst)
    print('  %d sounds' % len(names))

    if args.vpk:
        full = os.path.join(args.out, 'FNaF3_Vita_full.vpk')
        print('all-in-one VPK...')
        with zipfile.ZipFile(args.vpk) as src, zipfile.ZipFile(full, 'w', zipfile.ZIP_DEFLATED) as dst:
            ours = set()
            for root, _, files in os.walk(game):
                for fn in files:
                    ours.add('data/' + os.path.relpath(os.path.join(root, fn), game).replace(os.sep, '/'))
            for it in src.infolist():
                if it.filename not in ours:
                    dst.writestr(it, src.read(it.filename))
            for root, _, files in os.walk(game):
                for fn in files:
                    p = os.path.join(root, fn)
                    dst.write(p, 'data/' + os.path.relpath(p, game).replace(os.sep, '/'))
        print('  ' + full)
    print('done: copy %s to ux0:data/fnaf3/game/' % game)


if __name__ == '__main__':
    main()
