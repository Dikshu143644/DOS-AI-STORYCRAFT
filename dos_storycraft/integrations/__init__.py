"""Unified software integration adapters for DOS AI STORYCRAFT."""

from __future__ import annotations

from dos_storycraft.integrations.anim2d_adapter import Anim2DAdapter, extract_pose_landmarks
from dos_storycraft.integrations.audio_adapter import (
    AudioAdapter,
    extract_viseme_timeline,
    generate_music_bed,
    generate_sfx,
    mix_audio_tracks,
)
from dos_storycraft.integrations.base import AdapterCapability, AdapterRegistry, AdapterStatus, SoftwareAdapter
from dos_storycraft.integrations.blender_adapter import (
    BlenderAdapter,
    build_cinematic_3d_vfx_script,
    build_hybrid_3d_backdrop_script,
    find_blender_exe,
    render_scene_script,
)
from dos_storycraft.integrations.external_adapters import (
    AudacityAdapter,
    GodotAdapter,
    KritaAdapter,
    ManimAdapter,
    NatronAdapter,
    OllamaAdapter,
    OpenToonzAdapter,
    SynfigAdapter,
)
from dos_storycraft.integrations.ffmpeg_adapter import (
    FFmpegAdapter,
    apply_color_grade,
    concat_videos,
    find_ffmpeg_exe,
    frames_to_mp4,
    mux_audio_video,
    probe_media,
)
from dos_storycraft.integrations.web_motion_adapter import WebMotionAdapter, find_chromium_exe


def create_default_registry() -> AdapterRegistry:
    """Create and populate the default registry with all native and external software adapters."""
    reg = AdapterRegistry()
    for adapter in (
        FFmpegAdapter(),
        BlenderAdapter(),
        Anim2DAdapter(),
        WebMotionAdapter(),
        AudioAdapter(),
        OpenToonzAdapter(),
        SynfigAdapter(),
        KritaAdapter(),
        NatronAdapter(),
        GodotAdapter(),
        ManimAdapter(),
        AudacityAdapter(),
        OllamaAdapter(),
    ):
        reg.register(adapter)
    return reg


__all__ = [
    "AdapterCapability",
    "AdapterRegistry",
    "AdapterStatus",
    "Anim2DAdapter",
    "AudacityAdapter",
    "AudioAdapter",
    "BlenderAdapter",
    "FFmpegAdapter",
    "GodotAdapter",
    "KritaAdapter",
    "ManimAdapter",
    "NatronAdapter",
    "OllamaAdapter",
    "OpenToonzAdapter",
    "SoftwareAdapter",
    "SynfigAdapter",
    "WebMotionAdapter",
    "apply_color_grade",
    "build_cinematic_3d_vfx_script",
    "build_hybrid_3d_backdrop_script",
    "concat_videos",
    "create_default_registry",
    "extract_pose_landmarks",
    "extract_viseme_timeline",
    "find_blender_exe",
    "find_chromium_exe",
    "find_ffmpeg_exe",
    "frames_to_mp4",
    "generate_music_bed",
    "generate_sfx",
    "mix_audio_tracks",
    "mux_audio_video",
    "probe_media",
    "render_scene_script",
]
