---
name: color-grading
description: Shot-to-shot color matching, Rec.709 / AgX look development, 3D LUT (.cube) application, split-tone teal-orange / anime pastel / noir grades, and skin-tone vectorscope protection via FFmpeg and Blender.
tools:
  - ffmpeg
  - blender
  - python
version: "1.0.0"
---

## Overview

`color-grading` ensures visual cohesion across every shot of a film, locking white balance, shadow density, highlight roll-off, and stylistic palette. It applies shot-level primary corrections (exposure, lift/gamma/gain, white-balance match), generates or loads `.cube` 3D LUTs, protects natural skin tones (and locked `CharacterBible` hues), and verifies broadcast-safe Rec.709 legal levels (`[16, 235]` or full-range `0–255` sRGB consistency) via FFmpeg `signalstats` and `colorbalance`/`curves`/`lut3d`.

## Tools & Dependencies

- **FFmpeg**: `lut3d`, `colorbalance`, `curves`, `eq`, `hue`, `signalstats`, `vectorscope` / `waveform` diagnostic frames.
- **Blender 5.1.2 (`bpy`)**: `view_settings.view_transform = 'AgX'`, `use_curve_mapping`, `CompositorNodeColorBalance` (`LIFT_GAMMA_GAIN`).
- **Python 3.11+ (`numpy`, `Pillow`)**: Procedural `.cube` 3D LUT generator (`33x33x33` tetrahedral/trilinear table) and shot-to-shot histogram matching.

## Workflow

1. **Select Master Look Profile**:
   - Map `ProductionPlan.visual_style` / `SceneSpec.mood` to a grading profile:
     - `cinematic_teal_orange`: Cool shadow lift (`b=+0.04, r=-0.03`), warm mid/highlight skin protection (`r=+0.04, b=-0.03`), gentle S-curve contrast.
     - `anime_vibrant`: Clean lifted whites, subtle cool shadow tint, `+10%` vibrance without crushing dark hair inks.
     - `noir_high_contrast`: Desaturated `0.35`, deep blacks (`lift=-0.04`), crisp specular curve.
     - `warm_storybook`: Golden `3800 K` highlight bias, soft shadow floor (`black_point >= 0.04`).
2. **Primary Shot Matching (Cross-Shot Consistency)**:
   - Measure `YAVG`, `YMIN`, `YMAX`, `SATAVG` across all shots in the same `SceneSpec` via `ffprobe` / `ffmpeg -vf signalstats`.
   - Normalize exposure/gamma deltas so consecutive cuts within a scene stay within `+/- 8` luma units (`YAVG`).
3. **Generate or Apply `.cube` 3D LUT**:
   - Write deterministic `33x33x33` `.cube` LUT file (or apply `colorbalance` + `curves` directly in FFmpeg) so every shot receives the exact same color transform.
4. **Protect Character Identity & Skin Tones**:
   - Keep hue shift `<= 6°` in skin-tone / `CharacterBible.palette_hex` bands; verify flat-shaded 2D characters do not drift outside Delta-E tolerance.
5. **Verify Legal Dynamic Range & Scopes**:
   - Run `signalstats` check on graded output: confirm zero crushed clipping (`YMIN >= 4` unless noir) and zero blown-out plateaus (`YMAX <= 252`).

## Examples

### Example 1: Generating a Custom `33x33x33` `.cube` 3D LUT in Python
```python
import numpy as np

def write_cinematic_cube_lut(path: str, size: int = 33, shadow_cool: float = 0.035, warm_hi: float = 0.03) -> None:
    """Write a smooth S-curve + split-tone 33x33x33 .cube 3D LUT."""
    grid = np.linspace(0.0, 1.0, size)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"TITLE \"DOS_Cinematic_Grade\"\nLUT_3D_SIZE {size}\n")
        for b in grid:
            for g in grid:
                for r in grid:
                    # Gentle S-curve contrast
                    def s_curve(x: float) -> float:
                        return float(np.clip(x - 0.06 * np.sin(2.0 * np.pi * x), 0.0, 1.0))
                    rr, gg, bb = s_curve(r), s_curve(g), s_curve(b)
                    luma = 0.2126 * rr + 0.7152 * gg + 0.0722 * bb
                    # Cool shadows, warm highlights
                    rr = np.clip(rr - shadow_cool * (1.0 - luma) + warm_hi * luma, 0.0, 1.0)
                    bb = np.clip(bb + shadow_cool * (1.0 - luma) - warm_hi * luma, 0.0, 1.0)
                    f.write(f"{rr:.6f} {gg:.6f} {bb:.6f}\n")
```

### Example 2: FFmpeg `.cube` LUT + Subtle Vibrance Application
```bash
ffmpeg -y -i edited_master.mp4 -vf "lut3d=file=cinematic_grade.cube:interp=tetrahedral,eq=saturation=1.08" \
  -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a copy graded_master.mp4
```

## Input / Output Formats

- **Inputs**: `edited_master.mp4` or per-shot plates, `SceneSpec.mood`, optional `CharacterBible` palette locks.
- **Outputs**: `grade_<style>.cube` LUT, `graded_master.mp4`, `color_telemetry.json` (`YAVG`, `YMIN`, `YMAX`, `SATAVG`).

## Quality Standards

- **Shot-to-Shot Continuity**: Adjacent shots within the same scene match median luma within `+/- 10` (`8-bit` scale) unless an intentional flash/cut-to-dark occurs.
- **Zero Banding**: `10-bit` or `tetrahedral` LUT interpolation used prior to `yuv420p` encoding with optional subtle dither.
- **Character Palette Preservation**: Core brand/character colors remain recognizable (`hue_drift <= 8°`).

## Error Handling

- **Windows Path Backslash Issue in FFmpeg `lut3d`**: Escape colons/backslashes (`C\\:/path/grade.cube`) or pass relative path from working directory.
- **Over-Saturated Clipping (`SATMAX > 120`)**: Clamp saturation boost to `<= 1.12` and apply highlight saturation roll-off in `.cube` generator.
- **Flat 2D Explainer Washed Out by `AgX` / Heavy S-Curve**: Bypass heavy `.cube` contrast on `tech_explainer` / `motion_graphics` workflows and preserve exact hex colors (`Standard` view transform).

## Reference Documentation

- `skills/node-compositing/SKILL.md`
- `skills/cinematic-lighting/SKILL.md`
- `skills/character-consistency/SKILL.md`
