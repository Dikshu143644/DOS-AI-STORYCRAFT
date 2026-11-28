"""Specialist AI agents package for DOS AI STORYCRAFT."""

from dos_storycraft.agents.animation import (
    Animation2DAgent,
    Animation3DAgent,
    AnimeAgent,
    CartoonAgent,
    ExplainerVideoAgent,
    HybridRealityAgent,
    MotionCaptureAgent,
)
from dos_storycraft.agents.post_audio import (
    ColorGradingAgent,
    CompositingAgent,
    LipSyncAgent,
    MusicScoringAgent,
    RenderingAgent,
    SoundDesignAgent,
    VideoEditingAgent,
    VoiceDialogueAgent,
)
from dos_storycraft.agents.preproduction import (
    CharacterConsistencyAgent,
    CharacterDesignAgent,
    CreativeDirectorAgent,
    EnvironmentDesignAgent,
    StoryboardAgent,
    StorytellingAgent,
)
from dos_storycraft.agents.registry import DEFAULT_AGENT_CLASSES, AgentRegistry
from dos_storycraft.agents.studio_ops import (
    PublishingExportAgent,
    QualityControlAgent,
    ResearchInnovationAgent,
    ResourceManagementAgent,
    SoftwareIntegrationAgent,
)
from dos_storycraft.agents.visual_fx import (
    CinematographyAgent,
    MotionGraphicsAgent,
    ParticleEffectsAgent,
    ProceduralGraphicsAgent,
    VFXAgent,
    VolumetricSimulationAgent,
)

__all__ = [
    "AgentRegistry",
    "DEFAULT_AGENT_CLASSES",
    "CreativeDirectorAgent",
    "StorytellingAgent",
    "CharacterDesignAgent",
    "CharacterConsistencyAgent",
    "EnvironmentDesignAgent",
    "StoryboardAgent",
    "CartoonAgent",
    "AnimeAgent",
    "Animation2DAgent",
    "Animation3DAgent",
    "MotionCaptureAgent",
    "ExplainerVideoAgent",
    "HybridRealityAgent",
    "CinematographyAgent",
    "MotionGraphicsAgent",
    "VFXAgent",
    "ParticleEffectsAgent",
    "VolumetricSimulationAgent",
    "ProceduralGraphicsAgent",
    "SoundDesignAgent",
    "VoiceDialogueAgent",
    "LipSyncAgent",
    "MusicScoringAgent",
    "VideoEditingAgent",
    "CompositingAgent",
    "ColorGradingAgent",
    "RenderingAgent",
    "QualityControlAgent",
    "ResearchInnovationAgent",
    "SoftwareIntegrationAgent",
    "ResourceManagementAgent",
    "PublishingExportAgent",
]
