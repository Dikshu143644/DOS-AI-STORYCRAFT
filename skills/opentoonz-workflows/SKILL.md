---
name: opentoonz-workflows
description: Graceful OpenToonz project-file adapter and 2D Xsheet/TLV/TNZ pipeline bridge for cel cleanup, vector/raster level organization, palette swapping, and FFmpeg/PNG sequence exchange.
tools:
  - opentoonz_adapter
  - python
  - pillow
  - ffmpeg
version: "1.0.0"
---

## Overview

`opentoonz-workflows` implements DOS AI STORYCRAFT's graceful project-file adapter for **OpenToonz** (`ARCHITECTURE.md`). Even when OpenToonz GUI/CLI is absent or headless rendering is handled by Python/Chromium/Blender Grease Pencil, this skill generates valid OpenToonz `.tnz` XML scene files, exposure sheets (Xsheets), level directories (`drawings/`, `palettes/`), and `.tpl` color palettes—and ingests exported OpenToonz PNG/TGA cel levels back into the DOS compositor.

## Tools & Dependencies

- **Python 3.11+**: `xml.etree.ElementTree` (`.tnz` XML generation/parsing), `Pillow` (TGA/PNG RGBA normalization), `json`.
- **OpenToonz CLI (`OpenToonz_1.7.exe` / `tcomposer` optional)**: Invoked when installed; gracefully bypassed via Python raster/compositor fallback when absent.
- **FFmpeg**: Converts TGA/PNG cel sequences to ProRes 4444 or H.264 preview plates.

## Workflow

1. **Map `CharacterBible` to OpenToonz Palette Styles**:
   - Assign deterministic palette style indices (`Style 0`: transparent, `Style 1`: Ink `#14141A`, `Style 2..N`: `CharacterBible.palette_hex` fills & shadow tones).
2. **Generate Xsheet & Level Timing**:
   - Convert `ShotSpec` beat durations and `viseme_track.json` into discrete frame exposures (`1`..`N` on twos/ones) across columns: `Col1: BG`, `Col2: Char_Body`, `Col3: Char_Head`, `Col4: Mouth_LipSync`, `Col5: FX_Overlay`.
3. **Emit `.tnz` Scene Project Bundle**:
   - Write standard `.tnz` XML referencing `<camera>`, `<xsheet>`, `<levels>`, and `<output>` paths, plus corresponding PNG/SVG cel drawings per level.
4. **Execute Render or Graceful Fallback**:
   - If `OpenToonz` / `tcomposer` binary is detected, render scene via CLI; otherwise composite the exact Xsheet column stack natively in Python (`Pillow` alpha_composite in column order) so the pipeline never stalls.
5. **Register Project & Sequence in `AssetManager`**:
   - Store `.tnz` project file (`format="tnz"`) and rendered RGBA frames (`format="png"`).

## Examples

### Example 1: Generating a Minimal Valid OpenToonz `.tnz` Xsheet XML
```python
import xml.etree.ElementTree as ET

def build_tnz_scene(scene_name: str, width: int, height: int, fps: int, columns: list[dict]) -> str:
    root = ET.Element("tnz", version="1.20")
    props = ET.SubElement(root, "properties")
    cam = ET.SubElement(props, "camera")
    ET.SubElement(cam, "cameraSize").text = f"{width / 120.0:.4f} {height / 120.0:.4f}"
    ET.SubElement(cam, "cameraRes").text = f"{width} {height}"
    ET.SubElement(props, "fps").text = str(fps)

    xsheet = ET.SubElement(root, "xsheet")
    cols_el = ET.SubElement(xsheet, "columns")
    for idx, col in enumerate(columns):
        col_el = ET.SubElement(cols_el, "levelColumn", id=str(idx))
        cells = ET.SubElement(col_el, "cells")
        for row, drawing_id in col["exposures"]:
            ET.SubElement(cells, "cell", row=str(row), level=col["level"], fid=str(drawing_id))
    return ET.tostring(root, encoding="unicode")
```

## Input / Output Formats

- **Inputs**: `ShotSpec`, `CharacterBible`, pre-rendered cel PNGs (`level_A_0001.png`), optional `viseme_track.json`.
- **Outputs**:
  - OpenToonz project bundle: `output/opentoonz/<shot_id>/<shot_id>.tnz` + `drawings/`
  - Composited RGBA sequence: `output/shots/<shot_id>/ot_composite_%04d.png`

## Quality Standards

- **XML Schema Integrity**: Generated `.tnz` parses cleanly with `ElementTree` and preserves exact `fps` and `cameraRes`.
- **Zero Missing Xsheet References**: Every `fid` referenced in `<cells>` exists on disk inside `drawings/`.
- **Graceful Fallback Parity**: Python Xsheet fallback produces identical layer stacking order and frame count to native `tcomposer`.

## Error Handling

- **OpenToonz Binary Absent**: Log `info` notice ("OpenToonz binary not installed; executing native Python Xsheet compositor fallback") and continue seamlessly.
- **Corrupted/Unsupported `.tlv` Binary**: Export/use indexed PNG levels (`_0001.png`) as universal interchange rather than proprietary binary `.tlv`.
- **Column Length Mismatch**: Hold last non-empty cel exposure or pad transparent frame up to `total_frames`.

## Reference Documentation

- `ARCHITECTURE.md` (Graceful Project-File Adapters: OpenToonz)
- `skills/2d-character-animation/SKILL.md`
- `skills/lip-synchronization/SKILL.md`
