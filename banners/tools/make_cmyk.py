#!/usr/bin/env python3
"""
Convert the 8K sRGB banner PNGs to print-ready CMYK TIFF.

- Source profile : sRGB (working space of the generated artwork)
- Target profile : Coated FOGRA39 (ISO 12647-2:2004)  ->  banners/icc/CoatedFOGRA39.icc
- Intent         : relative colorimetric + black point compensation
- Total ink limit: 300 % (TAC), K-preserving so the blacks stay neutral on press
- Geometry       : untouched 3840 x 7680 px = 36 x 72 in at 106.67 ppi
- Container      : TIFF, Adobe Deflate, profile embedded in tag 34675

Usage: python make_cmyk.py [--limit 300]
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageCms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "8k")
OUT_DIR = os.path.join(ROOT, "cmyk")
PREVIEW_DIR = os.path.join(OUT_DIR, "proof-preview")
CMYK_PROFILE = os.path.join(ROOT, "icc", "CoatedFOGRA39.icc")
DPI = 106.6667          # 3840 px / 36 in
BAND = 768              # rows per colour-managed band (keeps RAM low)
FILES = ["01-FALCONS.png", "02-LIONS.png", "03-DOLPHINS.png"]


def to_cmyk(im, cmyk_prof, srgb_prof):
    """sRGB -> CMYK in horizontal bands, pasted into one CMYK canvas."""
    out = Image.new("CMYK", im.size)
    tr = ImageCms.buildTransform(
        srgb_prof, cmyk_prof, "RGB", "CMYK",
        renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
        flags=ImageCms.Flags.BLACKPOINTCOMPENSATION,
    )
    w, h = im.size
    for y in range(0, h, BAND):
        box = (0, y, w, min(y + BAND, h))
        out.paste(ImageCms.applyTransform(im.crop(box), tr), box[:2])
    return out


def clamp_tac(im, limit_pct):
    """Bring total area coverage down to `limit_pct`, holding K and C/M/Y hue."""
    limit = int(round(limit_pct * 2.55))
    c, m, y, k = im.split()
    C, M, Y, K = (np.asarray(ch, dtype=np.int16) for ch in (c, m, y, k))
    cmy = C + M + Y
    total = cmy + K
    over = total > limit
    # how much CMY we are allowed to keep under the limit
    allowed = np.clip(limit - K, 0, 765)
    scale = np.ones(total.shape, dtype=np.float32)
    nz = over & (cmy > 0)
    scale[nz] = allowed[nz] / cmy[nz]
    C = np.rint(C * scale).astype(np.int16)
    M = np.rint(M * scale).astype(np.int16)
    Y = np.rint(Y * scale).astype(np.int16)
    np.clip(C, 0, 255, out=C)
    np.clip(M, 0, 255, out=M)
    np.clip(Y, 0, 255, out=Y)
    # if K alone already exceeds the limit (shouldn't happen), pull K down too
    over_k = K > limit
    K[over_k] = limit
    new_total = (C + M + Y + K).astype(np.float32)
    stats = dict(
        before_max=float(total.max()) / 2.55,
        before_mean=float(total.mean()) / 2.55,
        after_max=float(new_total.max()) / 2.55,
        after_mean=float(new_total.mean()) / 2.55,
        clamped_px=int(nz.sum()),
        total_px=int(total.size),
    )
    chans = [Image.fromarray(a.astype(np.uint8), "L") for a in (C, M, Y, K)]
    return Image.merge("CMYK", chans), stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=float, default=300.0, help="total ink limit in %%")
    ap.add_argument("--no-clamp", action="store_true")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    cmyk_prof = ImageCms.getOpenProfile(CMYK_PROFILE)
    srgb_prof = ImageCms.createProfile("sRGB")
    prof_bytes = open(CMYK_PROFILE, "rb").read()

    for name in FILES:
        src = os.path.join(SRC_DIR, name)
        stem = os.path.splitext(name)[0]
        print(f"\n=== {stem}  <- {src}")
        im = Image.open(src).convert("RGB")
        cmyk = to_cmyk(im, cmyk_prof, srgb_prof)

        if not args.no_clamp:
            cmyk, st = clamp_tac(cmyk, args.limit)
            print("  TAC before max %.0f%% / mean %.0f%%  ->  after max %.0f%% / mean %.0f%%"
                  % (st["before_max"], st["before_mean"], st["after_max"], st["after_mean"]))
            print("  pixels over limit: %d / %d (%.1f%%)"
                  % (st["clamped_px"], st["total_px"], 100.0 * st["clamped_px"] / st["total_px"]))

        out_tif = os.path.join(OUT_DIR, f"{stem}_CMYK_FOGRA39_{int(args.limit)}TAC.tif")
        cmyk.save(out_tif, format="TIFF", compression="tiff_adobe_deflate",
                  dpi=(DPI, DPI), icc_profile=prof_bytes)
        print("  wrote %s  (%.1f MB)" % (out_tif, os.path.getsize(out_tif) / 1e6))

        # soft proof: what the press sheet approximates, back into sRGB for eyeballing
        proof = ImageCms.profileToProfile(
            cmyk, cmyk_prof, srgb_prof, outputMode="RGB",
            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
            flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
        pv = os.path.join(PREVIEW_DIR, f"{stem}_proof.jpg")
        proof.resize((960, 1920), Image.LANCZOS).save(pv, quality=88)
        print("  proof %s" % pv)


if __name__ == "__main__":
    sys.exit(main())
