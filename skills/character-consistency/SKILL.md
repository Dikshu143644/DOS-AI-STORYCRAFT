---
name: character-consistency
description: Enforces cross-shot character identity locks using deterministic CharacterBible hashes, palette Delta-E verification, proportion ratios, turnaround sheets, and AssetManager registration.
tools:
  - python
  - opencv
  - pillow
  - blender
version: "1.0.0"
---

## Overview

`character-consistency` prevents "character drift" across multi-shot, multi-engine productions (2D SVG, Grease Pencil, 3D Blender, and AI-assisted matte elements). It locks canonical proportions, hex color palettes, signature accessories, expression sheets, and deterministic `consistency_hash` signatures inside `AssetManager` (`dos_storycraft/assets/manager.py`), and runs automated perceptual/colorimetric checks on every rendered shot before QA approval.

## Tools & Dependencies

- **Python 3.11+**: `hashlib`, `json`, `numpy`, `Pillow`.
- **OpenCV (`cv2`)**: Histogram / LAB color-space extraction, bounding-box aspect ratio measurement, structural template matching.
- **DOS `AssetManager`**: Stores canonical `CharacterBible` JSON, turnaround references (`front`, `three_quarter`, `side`, `back`), and versioned hashes.

## Workflow

1. **Generate Canonical `CharacterBible` & `consistency_hash`**:
   - Freeze `palette_hex` (primary, secondary, accent, skin/fur, outline), `proportions` (`head_to_body_ratio`, `arm_to_torso`, `eye_scale`), and `signature_traits` (e.g., `red_scarf`, `chipped_left_ear`).
   - Compute deterministic SHA-256 `consistency_hash` over sorted canonical fields.
2. **Produce & Register Turnaround Reference Pack**:
   - Render neutral T/A-pose turnaround views (`front`, `3/4`, `side`, `back`) and 5 core expressions (`neutral`, `happy`, `sad`, `surprised`, `determined`).
   - Register in `AssetManager` with `asset_type="character"` and `checksum`.
3. **Inject Locked Tokens Into Downstream Shot Builders**:
   - Pass exact `palette_hex` and `proportions` dictionary directly into 2D SVG templates, Blender material slots, and storyboard prompts—never freehand hex values per shot.
4. **Automated Cross-Shot Identity Audit**:
   - Sample rendered character regions from each shot, convert RGB -> CIELAB (`cv2.cvtColor(..., cv2.COLOR_RGB2LAB)`), and verify nearest palette color distance `Delta-E76 <= 6.0` (or `<= 4.0` for flat 2D).
   - Verify head-to-body ratio on neutral standing frames within `+/- 8%` of `CharacterBible.proportions`.
5. **Flag & Remediate Drift**:
   - If a shot fails palette or trait verification, return `needs_revision` targeting the offending `shot_id` with exact palette/proportion delta.

## Examples

### Example 1: Deterministic `consistency_hash` & CIELAB Delta-E Check
```python
import hashlib
import json
import numpy as np

def compute_character_hash(bible_dict: dict) -> str:
    canonical = {
        "name": bible_dict["name"],
        "palette_hex": bible_dict["palette_hex"],
        "proportions": bible_dict["proportions"],
        "signature_traits": sorted(bible_dict.get("signature_traits", [])),
    }
    payload = json.dumps(canonical, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]

def hex_to_rgb(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], dtype=np.float32)
```

## Input / Output Formats

- **Inputs**:
  - Draft `CharacterBible` JSON
  - Rendered shot frame samples (`PNG` RGBA or RGB + mask)
- **Outputs**:
  - Locked `CharacterBible` JSON with `consistency_hash` and `reference_asset_ids`
  - Turnaround sheet (`output/assets/characters/<character_id>/turnaround.png`)
  - Identity audit report (`consistency_report.json` with per-shot `delta_e`, `proportion_error`, `passed`)

## Quality Standards

- **Color Fidelity**: Flat 2D palette Delta-E `<= 4.0`; shaded 3D/anime albedo sampling Delta-E `<= 8.0` under neutral lighting test.
- **Proportion Tolerance**: Head-to-body ratio variance `<= 8%` across neutral poses.
- **Trait Persistence**: 100% presence of `signature_traits` tokens across all shots where character is visible.
- **Hash Immutability**: Any edit to `palette_hex` or `proportions` increments `AssetRecord.version` and invalidates downstream shot cache.

## Error Handling

- **Lighting Tint Skewing Color Audit**: Evaluate albedo consistency on unlit/flat pass or normalize mean scene white-point before running CIELAB Delta-E check.
- **Missing Turnaround Asset**: Block animation stage and trigger character turnaround generation before allowing shot production.
- **Hash Collision / Stale Cache**: Compare `AssetRecord.checksum` against live `CharacterBible.consistency_hash`; purge stale shot intermediates on mismatch.

## Reference Documentation

- `dos_storycraft/core/models.py` (`CharacterBible`, `AssetRecord`)
- `dos_storycraft/assets/manager.py`
- `skills/2d-character-animation/SKILL.md`
- `skills/3d-character-animation/SKILL.md`
