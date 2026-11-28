---
name: storyboarding
description: Translates screenplays and creative briefs into structured SceneSpec/ShotSpec animatics with beat timing, rule-of-thirds/180-degree continuity, lens selection, and visual storyboard panels.
tools:
  - python
  - pillow
  - ffmpeg
  - chromium
version: "1.0.0"
---

## Overview

`storyboarding` converts narrative scripts into machine-executable `SceneSpec` and `ShotSpec` timelines alongside visual storyboard panels and an audio-timed animatic. It enforces cinematic continuity—preserving the **180-degree axis of action**, shot-size progression (`ELS -> WS -> MS -> CU -> ECU`), screen direction (`L->R` vs `R->L`), and exact time budgets matching `ProductionRequest.target_duration_sec`.

## Tools & Dependencies

- **Python 3.11+**: `pydantic`, `Pillow` (`ImageDraw`, `ImageFont`), `json`.
- **FFmpeg**: Assembles storyboard panels + scratch TTS dialogue into a timed animatic `.mp4` (`drawtext` timecode + shot IDs burned in).
- **Chromium**: Optional SVG/HTML storyboard contact sheet export.

## Workflow

1. **Parse Narrative Beats & Time Budget**:
   - Decompose script into scenes and beats; allocate `duration_sec` per `ShotSpec` so `sum(shot.duration_sec) == target_duration_sec` within `+/- 0.1s`.
   - Enforce minimum readable shot duration (`>= 1.2s` unless rapid montage `0.5s`–`0.8s`).
2. **Assign Shot Grammar & Axis Continuity**:
   - Select shot size (`establishing_wide`, `medium_two_shot`, `over_the_shoulder`, `close_up`, `insert`), focal length (`24mm`–`85mm`), and `camera_move` (`static`, `push_in`, `pan_right`, `dolly_track`, `handheld_micro`).
   - Track `screen_facing` (`left` / `right`) per character to guarantee 180-degree rule compliance unless a deliberate neutral crossing shot (`cutaway` / `dolly_arc`) bridges the axis flip.
3. **Render Annotated Storyboard Panels**:
   - Draw 16:9 (or requested `aspect_ratio`) panels showing horizon line, rule-of-thirds guides, character silhouette staging, and directional camera arrows (red = camera move, blue = subject motion).
4. **Build Timed Animatic**:
   - Concatenate panels with exact `duration_sec` holds and scratch audio track (`ffmpeg -f concat`) for early pacing review.
5. **Emit Validated `SceneSpec[]` JSON**:
   - Populate `dialogue`, `speaker_id`, `sfx_cues`, `vfx_cues`, `lighting_preset`, and `render_engine` per shot.

## Examples

### Example 1: Shot Time-Budget Normalization
```python
def normalize_shot_durations(shots: list[dict], target_total: float) -> list[dict]:
    raw_sum = sum(max(0.5, float(s["duration_sec"])) for s in shots)
    scale = target_total / raw_sum if raw_sum > 0 else 1.0
    adjusted = []
    acc = 0.0
    for idx, s in enumerate(shots):
        if idx == len(shots) - 1:
            dur = round(max(0.5, target_total - acc), 3)
        else:
            dur = round(max(0.5, float(s["duration_sec"]) * scale), 3)
            acc += dur
        adjusted.append({**s, "duration_sec": dur})
    return adjusted
```

## Input / Output Formats

- **Inputs**:
  - `ProductionRequest` (`brief`, `target_duration_sec`, `aspect_ratio`, `workflow`)
  - Structured script JSON (`scenes`, `dialogue_lines`, `beats`)
  - `CharacterBible[]`
- **Outputs**:
  - `scenes_manifest.json` (`List[SceneSpec]`)
  - Visual panels: `output/storyboard/panel_<shot_id>.png`
  - Contact sheet grid: `output/storyboard/storyboard_sheet.png`
  - Scratch animatic: `output/storyboard/animatic.mp4`

## Quality Standards

- **Duration Conservation**: `abs(sum(shot.duration_sec) - target_duration_sec) <= 0.15` seconds.
- **180-Degree Continuity**: Zero unmotivated screen-direction reversals between consecutive dialogue shots (`A->B` cut preserves eyeline polarity).
- **Dialogue Fit**: Every shot containing `dialogue` satisfies `shot.duration_sec >= word_count / 2.6 + 0.4` (avoids clipped speech).
- **Panel Completeness**: Every `ShotSpec` has a corresponding non-empty storyboard panel PNG and contact-sheet entry.

## Error Handling

- **Dialogue Exceeds Shot Duration**: Automatically extend `shot.duration_sec` to fit estimated TTS runtime and proportionally trim non-dialogue breathing shots.
- **180-Degree Axis Violation Detected**: Insert an `overhead` or `dolly_around` transition marker or mirror character screen-X placement in the offending shot.
- **Aspect Ratio Mismatch**: Derive panel canvas dimensions from `ProductionRequest.aspect_ratio` (`16:9` -> `1280x720`, `9:16` -> `720x1280`, `2.39:1` -> `1280x536`).

## Reference Documentation

- `dos_storycraft/core/models.py` (`SceneSpec`, `ShotSpec`, `ProductionRequest`)
- `skills/camera-direction/SKILL.md`
- `skills/dialogue-generation/SKILL.md`
