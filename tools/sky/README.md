# Sky and cloud pictures

All generated here by a volumetric cloud raymarcher (no downloaded assets, no third-party licence).

| File | Size | Use |
|---|---|---|
| `public/3d/sky_top.webp` | 4096x4096 | straight-down cloud picture, tiles in both directions, one tile = 420 m x 420 m |
| `public/3d/sky_dome.webp` | 4096x2048 | full equirectangular panorama |
| `public/3d/sky_band.webp` | 8192x1024 | detail strip, 360 deg, elevation +8 to -24 deg |
| `public/3d/sky_wisp.webp` | 1024x1024 | thin haze wisps, straight (not premultiplied) alpha, tiles |

All are sRGB, already tone mapped: draw them with an unlit material, `toneMapped: false`, `colorSpace = SRGBColorSpace`.

## Regenerate (from the project folder)

    bash tools/sky/build.sh                 # all; short locked runs, resumes from tools/sky/tiles/
    python tools/sky/grade.py tools/sky/tiles/top_4096  public/3d/sky_top.webp  QUALITY EXPOSURE
    (same for dome_4096, band_8192, wisp_1024; values used are in the table at the end)

After changing a shader, delete the matching folder in `tools/sky/tiles/` first, otherwise old tiles are reused.
Quick test: `python tools/sky/render.py top --w 1024 --spp 1 --out some/test/dir` (add `--crop x,y,w,h` for part of a full-size image).
`noise.frag` = tiling 3D noise, `clouds.frag` = marcher, `wisp.frag` = wisps, `grade.py` = tone map. The tiles are a cache (linear HDR float16) and can be deleted.

## Mapping (web axes: +x nose, +y up, +z right wing)

- **Top**: image right = +x, image up = -z (port wing). `u = x/420`, `v = -z/420` (v up). A `PlaneGeometry` rotated `-PI/2` about X matches directly. RepeatWrapping.
- **Dome**: `u = 0.5 + atan2(z, x)/(2 PI)`, top row = straight up. Centre column = nose, u 0.75 = right wing, u 0.25 = left wing, edges = tail. Same as three.js `EquirectangularReflectionMapping`, no rotation needed.
- **Band**: same `u`; image row from top = `(8 - elevationDeg) / 32`. Wrap S repeat, T clamp. Blend into the dome over about 1.5 deg at both edges.
- The panorama is at infinity. It was rendered from about 165 m above the middle of the cloud layer.

## Light

- Sun direction (towards the sun): normalize(-0.68, 0.42, -0.60) = (-0.680, 0.420, -0.600), about 25 deg high, behind and to the left. Right-hand windows see sunlit clouds; left-hand windows look towards the glow.
- Suggested aircraft lights (sRGB): sun `#ffd9a8`, sky `#8fb8ea`, bounce from the clouds below `#d9c3ae`. Start ratio sun : sky : bounce = 3 : 1 : 0.6.

## Final grade settings

| Picture | Quality | Exposure | Finish |
|---|---|---|---|
| top_4096 | 91 | .38 | 1 |
| band_8192 | 90 | .45 | 1 |
| dome_4096 | 90 | .45 | 1 (keep the same as the band so they join) |
| wisp_1024 | 88 | - | - |

## Average colours (sRGB)

Top: whole `#7e7b7b`, sunlit cloud `#bd9f86` (about 52 % of the area), shade and gaps `#3a5370`.
Panorama: zenith `#1552a1`, 10 deg up `#87abd8`, horizon `#cbced9` (use for fog), cloud sea `#908b8e`.

## Placing the top picture

The cloud lumps match the video when the frame shows about 200 to 240 m of cloud, so put the plane carrying this texture well below the aircraft
(roughly as far below it as the camera is above). At the aircraft's own height the lumps look too large and soft.
