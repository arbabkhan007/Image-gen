# CMYK print files

`banners/cmyk/*.tif` are the press files for the three house banners.

| Property | Value |
|---|---|
| Colour space | CMYK, **Coated FOGRA39 (ISO 12647-2:2004)** embedded (tag 34675) |
| Conversion | sRGB -> FOGRA39, relative colorimetric + black point compensation (ICC, not a naive `-colorspace CMYK`) |
| Total ink limit | **300 %** TAC, K preserved (30 % of pixels were above 300 % before clamping) |
| Size | 3840 x 7680 px, 106.67 ppi = **36 x 72 in** (3 x 6 ft) at 1:2 |
| Container | TIFF, Adobe Deflate (lossless), no alpha |

Also here:

- `banners/icc/CoatedFOGRA39.icc` - the profile actually used (Adobe Color Profile Bundling Agreement,
  see `CoatedFOGRA39.LICENSE.txt`), so you can re-run or re-convert identically.
- `banners/cmyk/proof-preview/*.jpg` - soft proof (CMYK rendered back to sRGB) to judge how the
  artwork will look on coated stock. No on-screen proof is colour-accurate; use these for layout only.
- `banners/tools/make_cmyk.py` - regenerate everything: `python make_cmyk.py --limit 300`

## Notes for the printer

- These are **coated-stock** numbers. PVC flex (1000-1200 GSM) is close to coated for ink uptake,
  but most Indian flex shops run ISO Coated v2 / FOGRA39 by default, so this profile is the right
  ask. If your shop specifies FOGRA51/52 (PSOcoated v3) or a wide-format GRACoL setup, say so and
  re-convert from the sRGB masters in `banners/8k/`.
- Rich black is already K-heavy with a small CMY support, so the black chevron flags and paint
  slashes will not print as washed grey.
- Metals: the gold is CMYK simulation only. If the gold needs to actually look metallic on a large
  banner, the usual route is spot/fluorescent yellow + magenta overprint, or a metallic substrate -
  that is a discussion with the shop, not something an ICC conversion can produce.
- Request a 1 m test strip: the lemon yellow and the simulated chrome-gold shift most under CMYK.
