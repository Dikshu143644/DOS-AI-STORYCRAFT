"""20 dedicated video production workflows and intelligent brief classifier for DOS AI STORYCRAFT."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from dos_storycraft.core.models import WorkflowType


def _stage(
    stage_id: str,
    name: str,
    agents: List[str],
    depends_on: Optional[List[str]] = None,
    parallel: bool = False,
    outputs: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Create a canonical DAG stage entry compatible with ProductionPlan.stages."""
    return {
        "stage_id": stage_id,
        "name": name,
        "agents": agents,
        "depends_on": list(depends_on or []),
        "parallel": parallel,
        "outputs": list(outputs or []),
    }


def _default_qa(
    min_score: float = 72.0,
    min_sharpness: float = 25.0,
    min_motion_delta: float = 0.25,
    min_brightness: float = 18.0,
    max_brightness: float = 238.0,
    min_contrast: float = 14.0,
    min_audio_rms_db: float = -36.0,
    max_av_drift_sec: float = 0.65,
    min_palette_match: float = 0.45,
) -> Dict[str, float]:
    return {
        "min_overall_score": min_score,
        "min_sharpness": min_sharpness,
        "min_motion_delta": min_motion_delta,
        "min_brightness": min_brightness,
        "max_brightness": max_brightness,
        "min_contrast": min_contrast,
        "min_audio_rms_db": min_audio_rms_db,
        "max_av_drift_sec": max_av_drift_sec,
        "min_palette_match": min_palette_match,
    }


class WorkflowSpec(BaseModel):
    """Declarative specification for one dedicated DOS AI STORYCRAFT production workflow."""

    workflow_type: WorkflowType
    name: str
    description: str
    default_style: str
    required_agents: List[str] = Field(default_factory=list)
    optional_agents: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    integrations: List[str] = Field(default_factory=list)
    stages: List[Dict[str, Any]] = Field(default_factory=list)
    qa_thresholds: Dict[str, float] = Field(default_factory=dict)
    classify_keywords: List[str] = Field(default_factory=list)


def _story_stages(
    visual_agents: List[str],
    vfx_agents: List[str],
    audio_agents: List[str],
    post_agents: List[str],
    include_character: bool = True,
) -> List[Dict[str, Any]]:
    """Build a clean, acyclic multi-stage DAG for narrative and visual workflows."""
    preprod_parallel = ["environment_design", "storyboard"]
    if include_character:
        preprod_parallel.insert(0, "character_design")

    return [
        _stage(
            "brief_and_script",
            "Story Architecture & Script",
            ["creative_director", "storytelling", "storytelling"],
            depends_on=[],
            parallel=False,
            outputs=["script", "scene_breakdown"],
        ),
        _stage(
            "preproduction_design",
            "Character, World & Storyboard Design",
            preprod_parallel,
            depends_on=["brief_and_script"],
            parallel=True,
            outputs=["character_bibles", "environment_specs", "storyboard"],
        ),
        _stage(
            "continuity_lock",
            "Asset & Identity Continuity Lock",
            ["character_consistency", "resource_management"],
            depends_on=["preproduction_design"],
            parallel=False,
            outputs=["locked_assets", "render_schedule"],
        ),
        _stage(
            "animation_and_camera",
            "Core Visual Generation & Camera Blocking",
            visual_agents,
            depends_on=["continuity_lock"],
            parallel=True,
            outputs=["raw_visual_layers", "camera_tracks"],
        ),
        _stage(
            "audio_production",
            "Voice, Foley SFX & Music Scoring",
            audio_agents,
            depends_on=["brief_and_script"],
            parallel=True,
            outputs=["voice_stems", "sfx_stems", "music_stem"],
        ),
        _stage(
            "vfx_and_lighting",
            "VFX Simulation, Lighting & Compositing",
            vfx_agents,
            depends_on=["animation_and_camera"],
            parallel=False,
            outputs=["composited_shots"],
        ),
        _stage(
            "editorial_and_mastering",
            "Editorial Assembly, Color Grade & Loudness Master",
            post_agents,
            depends_on=["vfx_and_lighting", "audio_production"],
            parallel=False,
            outputs=["master_mp4"],
        ),
        _stage(
            "qa_verification",
            "Automated Quality Control & Continuity Audit",
            ["quality_control"],
            depends_on=["editorial_and_mastering"],
            parallel=False,
            outputs=["qa_report"],
        ),
    ]


WORKFLOW_CATALOG: Dict[WorkflowType, WorkflowSpec] = {
    WorkflowType.CARTOON_2D: WorkflowSpec(
        workflow_type=WorkflowType.CARTOON_2D,
        name="2D Cartoon Production",
        description="Expressive 2D cel/vector character animation with squash-and-stretch, lip-sync visemes, and painted parallax backdrops.",
        default_style="bold_2d_cel_cartoon",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "cinematography",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["vfx", "voice_dialogue"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "storyboarding",
            "2d-character-animation",
            "lip-synchronization",
            "dialogue-generation",
            "sound-effects",
            "video-editing",
            "rendering",
        ],
        integrations=["opencv_2d", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio", "opentoonz_adapter", "synfig_adapter"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "cinematography"],
            vfx_agents=["vfx", "color_grading"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_palette_match=0.55),
        classify_keywords=[
            "2d cartoon", "cartoon", "cel animation", "saturday morning", "squash and stretch",
            "hand-drawn", "hand drawn", "2d animated", "2d character", "comic strip", "toon",
        ],
    ),
    WorkflowType.ANIME: WorkflowSpec(
        workflow_type=WorkflowType.ANIME,
        name="Anime Sakuga Production",
        description="High-impact Japanese anime aesthetics featuring dynamic impact frames, speedlines, cel shading, and expressive eyes.",
        default_style="modern_sakuga_anime",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "anime",
            "lip_sync",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["motion_graphics", "voice_dialogue"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "anime-production",
            "2d-character-animation",
            "lip-synchronization",
            "cinematic-lighting",
            "particle-simulations",
            "video-editing",
            "rendering",
        ],
        integrations=["opencv_2d", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio", "krita_adapter"],
        stages=_story_stages(
            visual_agents=["anime", "lip_sync", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=75.0, min_sharpness=30.0, min_palette_match=0.55),
        classify_keywords=[
            "anime", "sakuga", "manga", "shonen", "shojo", "mecha", "isekai", "ghibli",
            "cyberpunk anime", "japanese animation", "speedlines", "cel-shaded anime",
        ],
    ),
    WorkflowType.STORY_3D: WorkflowSpec(
        workflow_type=WorkflowType.STORY_3D,
        name="3D Animated Story",
        description="Full Blender 5.1 EEVEE 3D character storytelling with rigged geometry, procedural materials, three-point lighting, and camera choreography.",
        default_style="stylized_3d_eevee",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "animation_3d",
            "procedural_graphics",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["motion_capture", "lip_sync"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "blender-automation",
            "camera-direction",
            "cinematic-lighting",
            "particle-simulations",
            "dialogue-generation",
            "video-editing",
            "rendering",
        ],
        integrations=["blender_5", "ffmpeg", "edge_tts", "numpy_scipy_audio", "opencv_2d"],
        stages=_story_stages(
            visual_agents=["animation_3d", "animation_3d", "procedural_graphics", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_sharpness=22.0),
        classify_keywords=[
            "3d story", "3d animation", "pixar", "blender", "3d character", "3d short",
            "cgi", "3d film", "eevee", "3d animated", "claymation 3d",
        ],
    ),
    WorkflowType.CINEMATIC_FILM: WorkflowSpec(
        workflow_type=WorkflowType.CINEMATIC_FILM,
        name="Cinematic Film Short",
        description="Widescreen atmospheric film narrative with dramatic chiaroscuro lighting, depth-of-field, orchestral score, and filmic color grading.",
        default_style="anamorphic_cinematic_film",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "motion_capture",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["procedural_graphics", "voice_dialogue"],
        required_skills=[
            "storyboarding",
            "storyboarding",
            "blender-automation",
            "motion-capture",
            "camera-direction",
            "cinematic-lighting",
            "color-grading",
            "sound-effects",
            "rendering",
        ],
        integrations=["blender_5", "mediapipe_mocap", "ffmpeg", "edge_tts", "numpy_scipy_audio", "natron_adapter"],
        stages=_story_stages(
            visual_agents=["animation_3d", "motion_capture", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=76.0, min_contrast=18.0, min_brightness=14.0),
        classify_keywords=[
            "cinematic film", "short film", "cinema", "noir", "drama film", "anamorphic",
            "movie trailer", "live action style", "thriller", "featurette", "director cut",
        ],
    ),
    WorkflowType.ANIMAL_STORY: WorkflowSpec(
        workflow_type=WorkflowType.ANIMAL_STORY,
        name="Animal & Wildlife Story",
        description="Heartwarming anthropomorphic or wildlife character storytelling with expressive posture, nature ambience, and organic palettes.",
        default_style="warm_storybook_wildlife",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "cinematography",
            "volumetric_simulation",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "quality_control",
        ],
        optional_agents=["animation_3d", "vfx"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "2d-character-animation",
            "lip-synchronization",
            "sound-effects",
            "video-editing",
            "rendering",
        ],
        integrations=["opencv_2d", "blender_5", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "cinematography"],
            vfx_agents=["volumetric_simulation"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=72.0, min_palette_match=0.5),
        classify_keywords=[
            "animal", "fox", "cat", "dog", "wolf", "bear", "rabbit", "owl", "lion",
            "wildlife", "forest creature", "pet", "puppy", "kitten", "bird", "fable",
        ],
    ),
    WorkflowType.CHILDRENS_ANIMATION: WorkflowSpec(
        workflow_type=WorkflowType.CHILDRENS_ANIMATION,
        name="Children's Animated Story",
        description="Bright, gentle, friendly animation with rounded silhouettes, clear narration, upbeat playful SFX, and high-readability visuals.",
        default_style="bright_pastel_storybook",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "cinematography",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "voice_dialogue",
            "quality_control",
        ],
        optional_agents=["motion_graphics"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "2d-character-animation",
            "lip-synchronization",
            "dialogue-generation",
            "music-synchronization",
            "rendering",
        ],
        integrations=["opencv_2d", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "cinematography"],
            vfx_agents=["color_grading"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "voice_dialogue", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_brightness=45.0, max_brightness=245.0, min_palette_match=0.55),
        classify_keywords=[
            "kids", "children", "bedtime", "toddler", "preschool", "nursery", "fairy tale",
            "wholesome", "storybook", "child-friendly", "young audience", "lullaby",
        ],
    ),
    WorkflowType.EMOTIONAL_STORY: WorkflowSpec(
        workflow_type=WorkflowType.EMOTIONAL_STORY,
        name="Emotional & Poetic Short",
        description="Character-driven dramatic storytelling prioritizing facial nuance, soft atmospheric lighting, deliberate pacing, and lyrical score.",
        default_style="warm_painterly_drama",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "cinematography",
            "volumetric_simulation",
            "voice_dialogue",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["hybrid_reality", "sound_design"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "2d-character-animation",
            "camera-direction",
            "cinematic-lighting",
            "music-synchronization",
            "color-grading",
            "rendering",
        ],
        integrations=["opencv_2d", "blender_5", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "cinematography"],
            vfx_agents=["volumetric_simulation", "color_grading"],
            audio_agents=["voice_dialogue", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_motion_delta=0.18),
        classify_keywords=[
            "emotional", "heartwarming", "bittersweet", "tearjerker", "grief", "memory",
            "nostalgia", "touching", "poetic", "lonely", "reunion", "love story",
        ],
    ),
    WorkflowType.COMEDY: WorkflowSpec(
        workflow_type=WorkflowType.COMEDY,
        name="Comedy & Slapstick Short",
        description="Snappy comedic timing, exaggerated reaction poses, punchy foley accents, and brisk editorial cuts.",
        default_style="snappy_exaggerated_cartoon",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "cinematography",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "quality_control",
        ],
        optional_agents=["motion_graphics", "vfx"],
        required_skills=[
            "storyboarding",
            "2d-character-animation",
            "lip-synchronization",
            "sound-effects",
            "video-editing",
            "rendering",
        ],
        integrations=["opencv_2d", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "cinematography"],
            vfx_agents=["vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=72.0, min_motion_delta=0.35),
        classify_keywords=[
            "comedy", "funny", "slapstick", "hilarious", "parody", "satire", "sitcom",
            "gag", "humor", "humour", "prank", "comic", "witty",
        ],
    ),
    WorkflowType.FANTASY: WorkflowSpec(
        workflow_type=WorkflowType.FANTASY,
        name="Fantasy World & Magic",
        description="Mythic worldbuilding, glowing arcane spell VFX, volumetric ruins/forests, and epic symphonic ambience.",
        default_style="arcane_mythic_fantasy",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "character_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "procedural_graphics",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["animation_2d", "hybrid_reality"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "blender-automation",
            "cinematic-lighting",
            "particle-simulations",
            "music-synchronization",
            "rendering",
        ],
        integrations=["blender_5", "opencv_2d", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_3d", "procedural_graphics", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_contrast=16.0),
        classify_keywords=[
            "fantasy", "magic", "wizard", "dragon", "elf", "castle", "enchanted", "spell",
            "mythic", "kingdom", "quest", "alchemy", "sorcery", "ancient forest",
        ],
    ),
    WorkflowType.SCIFI: WorkflowSpec(
        workflow_type=WorkflowType.SCIFI,
        name="Sci-Fi & Cyberpunk",
        description="Futuristic habitats, holographic HUDs, neon reflections, space/cyber environments, and synthwave soundscapes.",
        default_style="neon_scifi_holo",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "motion_graphics",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["hybrid_reality", "procedural_graphics"],
        required_skills=[
            "storyboarding",
            "blender-automation",
            "svg-animation",
            "motion-graphics",
            "cinematic-lighting",
            "particle-simulations",
            "rendering",
        ],
        integrations=["blender_5", "chromium_webgl", "svg_canvas", "opencv_2d", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_3d", "motion_graphics", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_contrast=16.0),
        classify_keywords=[
            "sci-fi", "scifi", "science fiction", "spaceship", "cyberpunk", "robot", "android",
            "galaxy", "nebula", "starship", "futuristic", "hologram", "ai uprising", "mars",
        ],
    ),
    WorkflowType.EDUCATIONAL: WorkflowSpec(
        workflow_type=WorkflowType.EDUCATIONAL,
        name="Educational Lesson Video",
        description="Structured learning modules combining clear visual metaphors, animated callouts, clean voiceover, and synchronized captions.",
        default_style="clean_vector_educational",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "animation_2d",
            "voice_dialogue",
            "music_scoring",
            "sound_design",
            "video_editing",
            "voice_dialogue",
            "quality_control",
        ],
        optional_agents=["character_design"],
        required_skills=[
            "storyboarding",
            "motion-graphics",
            "2d-character-animation",
            "dialogue-generation",
            "video-editing",
            "rendering",
        ],
        integrations=["svg_canvas", "opencv_2d", "chromium_webgl", "ffmpeg", "edge_tts", "manim_adapter"],
        stages=_story_stages(
            visual_agents=["motion_graphics", "animation_2d"],
            vfx_agents=["color_grading"],
            audio_agents=["voice_dialogue", "music_scoring"],
            post_agents=["sound_design", "voice_dialogue", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=75.0, min_sharpness=32.0, min_brightness=35.0),
        classify_keywords=[
            "educational", "lesson", "teach", "tutorial", "course", "curriculum", "learn",
            "classroom", "history lesson", "geography", "study guide", "how it works",
        ],
    ),
    WorkflowType.SCIENTIFIC_EXPLAINER: WorkflowSpec(
        workflow_type=WorkflowType.SCIENTIFIC_EXPLAINER,
        name="Scientific Explainer",
        description="Precision visual explanation of physics, biology, chemistry, or mathematics using animated diagrams, 3D molecules, and formulas.",
        default_style="precision_science_viz",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "animation_3d",
            "vfx",
            "voice_dialogue",
            "music_scoring",
            "sound_design",
            "video_editing",
            "voice_dialogue",
            "quality_control",
        ],
        optional_agents=["cinematography"],
        required_skills=[
            "storyboarding",
            "motion-graphics",
            "svg-animation",
            "blender-automation",
            "dialogue-generation",
            "rendering",
        ],
        integrations=["svg_canvas", "chromium_webgl", "blender_5", "ffmpeg", "edge_tts", "manim_adapter"],
        stages=_story_stages(
            visual_agents=["motion_graphics", "animation_3d"],
            vfx_agents=["vfx"],
            audio_agents=["voice_dialogue", "music_scoring"],
            post_agents=["sound_design", "voice_dialogue", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=76.0, min_sharpness=35.0),
        classify_keywords=[
            "scientific", "science", "physics", "quantum", "molecule", "dna", "biology",
            "chemistry", "astrophysics", "black hole", "neuroscience", "mathematics", "theorem",
        ],
    ),
    WorkflowType.TECH_EXPLAINER: WorkflowSpec(
        workflow_type=WorkflowType.TECH_EXPLAINER,
        name="Tech & Architecture Explainer",
        description="Crisp SaaS, AI, cloud, and software architecture walkthroughs with animated node graphs, UI mockups, and kinetic typography.",
        default_style="dark_glass_tech_ui",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "cinematography",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "voice_dialogue",
            "quality_control",
        ],
        optional_agents=["animation_3d"],
        required_skills=[
            "storyboarding",
            "motion-graphics",
            "svg-animation",
            "dialogue-generation",
            "video-editing",
            "rendering",
        ],
        integrations=["chromium_webgl", "svg_canvas", "opencv_2d", "ffmpeg", "edge_tts"],
        stages=_story_stages(
            visual_agents=["motion_graphics", "cinematography"],
            vfx_agents=["color_grading"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "voice_dialogue", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=76.0, min_sharpness=35.0),
        classify_keywords=[
            "tech explainer", "software", "saas", "api", "architecture", "cloud", "neural network",
            "blockchain", "microservice", "kubernetes", "llm", "ai agent", "developer tool",
        ],
    ),
    WorkflowType.PRODUCT_COMMERCIAL: WorkflowSpec(
        workflow_type=WorkflowType.PRODUCT_COMMERCIAL,
        name="Product Launch Commercial",
        description="High-polish studio product showcase with turntable hero lighting, macro camera sweeps, kinetic value-prop callouts, and punchy audio.",
        default_style="studio_hero_commercial",
        required_agents=[
            "creative_director",
            "storytelling",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "procedural_graphics",
            "motion_graphics",
            "cinematography",
            "volumetric_simulation",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["vfx"],
        required_skills=[
            "blender-automation",
            "camera-direction",
            "cinematic-lighting",
            "motion-graphics",
            "sound-effects",
            "rendering",
        ],
        integrations=["blender_5", "chromium_webgl", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_3d", "procedural_graphics", "motion_graphics", "cinematography"],
            vfx_agents=["volumetric_simulation", "color_grading"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=78.0, min_sharpness=32.0, min_contrast=18.0),
        classify_keywords=[
            "commercial", "product launch", "advertisement", "ad spot", "promo", "brand film",
            "sneaker", "headphones", "watch", "smartphone", "showcase", "marketing video",
        ],
    ),
    WorkflowType.MOTION_GRAPHICS: WorkflowSpec(
        workflow_type=WorkflowType.MOTION_GRAPHICS,
        name="Motion Graphics & Kinetic Type",
        description="Abstract geometric choreography, HUD infographics, kinetic typography, and beat-locked vector transitions.",
        default_style="kinetic_vector_motion",
        required_agents=[
            "creative_director",
            "storytelling",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "vfx",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["voice_dialogue", "voice_dialogue"],
        required_skills=[
            "motion-graphics",
            "svg-animation",
            "particle-simulations",
            "music-synchronization",
            "video-editing",
            "rendering",
        ],
        integrations=["svg_canvas", "chromium_webgl", "opencv_2d", "ffmpeg", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["motion_graphics"],
            vfx_agents=["vfx", "color_grading"],
            audio_agents=["sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=75.0, min_sharpness=34.0, min_motion_delta=0.35),
        classify_keywords=[
            "motion graphics", "kinetic typography", "infographic", "title sequence", "logo reveal",
            "hud", "abstract shapes", "vector motion", "broadcast package", "lower thirds",
        ],
    ),
    WorkflowType.DOCUMENTARY: WorkflowSpec(
        workflow_type=WorkflowType.DOCUMENTARY,
        name="Animated Documentary",
        description="Informative documentary narrative blending archival-style reconstructions, map/timeline motion graphics, and authoritative narration.",
        default_style="editorial_docu_motion",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "animation_2d",
            "cinematography",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "voice_dialogue",
            "quality_control",
        ],
        optional_agents=["animation_3d"],
        required_skills=[
            "storyboarding",
            "motion-graphics",
            "camera-direction",
            "dialogue-generation",
            "sound-effects",
            "rendering",
        ],
        integrations=["svg_canvas", "opencv_2d", "blender_5", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["motion_graphics", "animation_2d", "cinematography"],
            vfx_agents=["color_grading"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "voice_dialogue", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_audio_rms_db=-32.0),
        classify_keywords=[
            "documentary", "docuseries", "biography", "historical", "archive", "investigation",
            "true story", "chronicle", "deep dive", "narration essay",
        ],
    ),
    WorkflowType.GAME_CINEMATIC: WorkflowSpec(
        workflow_type=WorkflowType.GAME_CINEMATIC,
        name="Game Cinematic & Trailer",
        description="High-octane real-time 3D cutscene aesthetics with dramatic camera sweeps, particle combat VFX, and trailer sound design.",
        default_style="unreal_style_3d_cinematic",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "character_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_3d",
            "animation_3d",
            "motion_capture",
            "procedural_graphics",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["motion_graphics"],
        required_skills=[
            "storyboarding",
            "blender-automation",
            "motion-capture",
            "camera-direction",
            "cinematic-lighting",
            "particle-simulations",
            "sound-effects",
            "rendering",
        ],
        integrations=["blender_5", "mediapipe_mocap", "chromium_webgl", "ffmpeg", "edge_tts", "numpy_scipy_audio", "godot_adapter"],
        stages=_story_stages(
            visual_agents=["animation_3d", "animation_3d", "motion_capture", "cinematography"],
            vfx_agents=["procedural_graphics", "volumetric_simulation", "vfx"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=76.0, min_motion_delta=0.35),
        classify_keywords=[
            "game cinematic", "game trailer", "cutscene", "boss fight", "rpg", "esports",
            "unreal", "godot", "video game", "teaser trailer", "lore trailer",
        ],
    ),
    WorkflowType.MUSIC_SYNC: WorkflowSpec(
        workflow_type=WorkflowType.MUSIC_SYNC,
        name="Music-Synced Visualizer & MV",
        description="Beat-synchronized visual choreography driven by tempo, rhythmic transitions, audio-reactive shaders, and visual storytelling.",
        default_style="beat_reactive_neon_motion",
        required_agents=[
            "creative_director",
            "storyboard",
            "character_consistency",
            "resource_management",
            "motion_graphics",
            "anime",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "music_scoring",
            "sound_design",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["character_design", "hybrid_reality"],
        required_skills=[
            "music-synchronization",
            "motion-graphics",
            "svg-animation",
            "particle-simulations",
            "video-editing",
            "sound-effects",
            "rendering",
        ],
        integrations=["chromium_webgl", "svg_canvas", "opencv_2d", "ffmpeg", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["motion_graphics", "anime", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx"],
            audio_agents=["music_scoring", "sound_design"],
            post_agents=["sound_design", "color_grading", "video_editing"],
            include_character=False,
        ),
        qa_thresholds=_default_qa(min_score=74.0, min_motion_delta=0.45, min_audio_rms_db=-28.0),
        classify_keywords=[
            "music video", "music sync", "beat sync", "bpm", "rhythm", "visualizer",
            "audio reactive", "lyric video", "synthwave", "concert", "edm", "lo-fi",
        ],
    ),
    WorkflowType.HYBRID_REALITY: WorkflowSpec(
        workflow_type=WorkflowType.HYBRID_REALITY,
        name="DOS Hybrid Reality Animation",
        description="Flagship DOS methodology fusing 2D cel characters, 3D Blender volumetric sets, dynamic rim-light matching, HUD/SVG overlays, and procedural particles.",
        default_style="cel_in_3d_volumetric",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "character_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "lip_sync",
            "animation_3d",
            "motion_graphics",
            "cinematography",
            "volumetric_simulation",
            "vfx",
            "hybrid_reality",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "color_grading",
            "quality_control",
        ],
        optional_agents=["motion_capture", "research_innovation"],
        required_skills=[
            "storyboarding",
            "character-consistency",
            "2d-character-animation",
            "blender-automation",
            "motion-graphics",
            "cinematic-lighting",
            "particle-simulations",
            "hybrid-animation",
            "video-editing",
            "rendering",
        ],
        integrations=["blender_5", "opencv_2d", "svg_canvas", "chromium_webgl", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "lip_sync", "animation_3d", "motion_graphics", "cinematography"],
            vfx_agents=["volumetric_simulation", "vfx", "hybrid_reality"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "color_grading", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=77.0, min_sharpness=28.0, min_contrast=16.0, min_palette_match=0.5),
        classify_keywords=[
            "hybrid reality", "hybrid", "2d and 3d", "2d in 3d", "2d over 3d", "mixed media",
            "spider-verse", "arcane", "cel in 3d", "diorama", "2d character in 3d", "multi-layer composite",
        ],
    ),
    WorkflowType.CUSTOM: WorkflowSpec(
        workflow_type=WorkflowType.CUSTOM,
        name="Custom Adaptive Pipeline",
        description="Flexible general-purpose production pipeline dynamically assembled by the Central Director for bespoke creative briefs.",
        default_style="adaptive_hybrid_clean",
        required_agents=[
            "creative_director",
            "storytelling",
            "storytelling",
            "character_design",
            "environment_design",
            "storyboard",
            "character_consistency",
            "resource_management",
            "animation_2d",
            "cinematography",
            "volumetric_simulation",
            "voice_dialogue",
            "sound_design",
            "music_scoring",
            "sound_design",
            "video_editing",
            "quality_control",
        ],
        optional_agents=[
            "animation_3d",
            "motion_graphics",
            "vfx",
            "hybrid_reality",
            "color_grading",
            "research_innovation",
        ],
        required_skills=[
            "storyboarding",
            "storyboarding",
            "2d-character-animation",
            "camera-direction",
            "dialogue-generation",
            "video-editing",
            "rendering",
        ],
        integrations=["opencv_2d", "blender_5", "svg_canvas", "ffmpeg", "edge_tts", "numpy_scipy_audio"],
        stages=_story_stages(
            visual_agents=["animation_2d", "cinematography"],
            vfx_agents=["volumetric_simulation"],
            audio_agents=["voice_dialogue", "sound_design", "music_scoring"],
            post_agents=["sound_design", "video_editing"],
        ),
        qa_thresholds=_default_qa(min_score=70.0),
        classify_keywords=[
            "custom", "experimental", "bespoke", "hybrid prototype", "general video",
        ],
    ),
}


# Priority tie-breaking order when two workflows receive identical keyword scores.
_TIE_BREAK_PRIORITY: List[WorkflowType] = [
    WorkflowType.HYBRID_REALITY,
    WorkflowType.SCIENTIFIC_EXPLAINER,
    WorkflowType.TECH_EXPLAINER,
    WorkflowType.PRODUCT_COMMERCIAL,
    WorkflowType.GAME_CINEMATIC,
    WorkflowType.MUSIC_SYNC,
    WorkflowType.ANIME,
    WorkflowType.CARTOON_2D,
    WorkflowType.STORY_3D,
    WorkflowType.CINEMATIC_FILM,
    WorkflowType.CHILDRENS_ANIMATION,
    WorkflowType.ANIMAL_STORY,
    WorkflowType.FANTASY,
    WorkflowType.SCIFI,
    WorkflowType.COMEDY,
    WorkflowType.EMOTIONAL_STORY,
    WorkflowType.MOTION_GRAPHICS,
    WorkflowType.DOCUMENTARY,
    WorkflowType.EDUCATIONAL,
    WorkflowType.CUSTOM,
]


def get_workflow_spec(workflow_type: WorkflowType | str) -> WorkflowSpec:
    """Return the WorkflowSpec for a WorkflowType or string identifier."""
    wt = WorkflowType(workflow_type) if isinstance(workflow_type, str) else workflow_type
    return WORKFLOW_CATALOG[wt]


def list_workflows() -> List[WorkflowSpec]:
    """Return all 20 workflow specifications in canonical order."""
    return [WORKFLOW_CATALOG[wt] for wt in WorkflowType]


def validate_workflow_dag(spec: WorkflowSpec) -> Dict[str, Any]:
    """Verify stage dependencies form a valid directed acyclic graph (DAG)."""
    stage_ids = {s["stage_id"] for s in spec.stages}
    deps_map: Dict[str, List[str]] = {s["stage_id"]: list(s.get("depends_on", [])) for s in spec.stages}
    missing_refs: List[str] = []
    for sid, deps in deps_map.items():
        for d in deps:
            if d not in stage_ids:
                missing_refs.append(f"{sid}->{d}")

    # Kahn's topological sort check
    in_deg = {sid: len([d for d in deps if d in stage_ids]) for sid, deps in deps_map.items()}
    rev: Dict[str, List[str]] = {sid: [] for sid in stage_ids}
    for sid, deps in deps_map.items():
        for d in deps:
            if d in stage_ids:
                rev[d].append(sid)

    queue = [sid for sid, deg in in_deg.items() if deg == 0]
    visited: List[str] = []
    while queue:
        cur = queue.pop(0)
        visited.append(cur)
        for nxt in rev[cur]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                queue.append(nxt)

    return {
        "valid": not missing_refs and len(visited) == len(stage_ids),
        "missing_refs": missing_refs,
        "has_cycle": len(visited) != len(stage_ids),
        "topological_order": visited,
    }


def classify_brief(brief: str) -> WorkflowType:
    """Intelligently classify a natural language creative brief into one of the 20 WorkflowTypes."""
    text = (brief or "").strip().lower()
    if not text:
        return WorkflowType.CUSTOM

    scores: Dict[WorkflowType, float] = {wt: 0.0 for wt in WorkflowType}

    # 1. Keyword and multi-word phrase matching
    for wt, spec in WORKFLOW_CATALOG.items():
        for kw in spec.classify_keywords:
            kw_low = kw.lower()
            if " " in kw_low or "-" in kw_low:
                if kw_low in text:
                    scores[wt] += 3.5 + 0.5 * kw_low.count(" ")
            else:
                if re.search(rf"\b{re.escape(kw_low)}\b", text):
                    scores[wt] += 2.0

    # 2. Structural intent signals (combining dimensions, formats, and domain cues)
    if re.search(r"\b(2d|cel)\b", text) and re.search(r"\b(3d|blender|volumetric|real)\b", text):
        scores[WorkflowType.HYBRID_REALITY] += 4.5
    if re.search(r"\b(explain|explaining|how\s+\w+\s+works|diagram|visualize)\b", text):
        if re.search(r"\b(code|api|cloud|ai|software|database|server|app|system)\b", text):
            scores[WorkflowType.TECH_EXPLAINER] += 2.5
        elif re.search(r"\b(cell|atom|physics|chemistry|biology|math|equation|planet|energy)\b", text):
            scores[WorkflowType.SCIENTIFIC_EXPLAINER] += 2.5
        else:
            scores[WorkflowType.EDUCATIONAL] += 1.5
    if re.search(r"\b(buy|launch|product|feature|brand|introducing|shop|pricing)\b", text):
        scores[WorkflowType.PRODUCT_COMMERCIAL] += 2.0
    if re.search(r"\b(beat|tempo|bpm|chorus|drop|song|track|audio-reactive)\b", text):
        scores[WorkflowType.MUSIC_SYNC] += 2.0

    best_score = max(scores.values())
    if best_score <= 0.0:
        return WorkflowType.CUSTOM

    tied = [wt for wt, sc in scores.items() if sc == best_score]
    for wt in _TIE_BREAK_PRIORITY:
        if wt in tied:
            return wt
    return tied[0]
