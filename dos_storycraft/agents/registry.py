"""AgentRegistry for discovering, grouping, and instantiating all DOS AI STORYCRAFT specialist agents."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Type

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
from dos_storycraft.core.contracts import AgentDefinition, BaseAgent

DEFAULT_AGENT_CLASSES: List[Type[BaseAgent]] = [
    # Preproduction (6)
    CreativeDirectorAgent,
    StorytellingAgent,
    CharacterDesignAgent,
    CharacterConsistencyAgent,
    EnvironmentDesignAgent,
    StoryboardAgent,
    # Animation (7: 6 core + HybridRealityAgent bonus)
    CartoonAgent,
    AnimeAgent,
    Animation2DAgent,
    Animation3DAgent,
    MotionCaptureAgent,
    ExplainerVideoAgent,
    HybridRealityAgent,
    # Visual FX & Camera (6)
    CinematographyAgent,
    MotionGraphicsAgent,
    VFXAgent,
    ParticleEffectsAgent,
    VolumetricSimulationAgent,
    ProceduralGraphicsAgent,
    # Post & Audio (8: 7 core + MusicScoringAgent bonus)
    SoundDesignAgent,
    VoiceDialogueAgent,
    LipSyncAgent,
    MusicScoringAgent,
    VideoEditingAgent,
    CompositingAgent,
    ColorGradingAgent,
    RenderingAgent,
    # Studio Ops (5)
    QualityControlAgent,
    ResearchInnovationAgent,
    SoftwareIntegrationAgent,
    ResourceManagementAgent,
    PublishingExportAgent,
]


class AgentRegistry:
    """Registry managing all 32 DOS AI STORYCRAFT specialist agents."""

    def __init__(self, auto_register: bool = True) -> None:
        self._agents: Dict[str, BaseAgent] = {}
        if auto_register:
            self.register_defaults()

    def register(self, agent: BaseAgent) -> None:
        self._agents[agent.agent_id] = agent

    def register_defaults(self) -> None:
        for cls in DEFAULT_AGENT_CLASSES:
            self.register(cls())

    def get(self, agent_id: str) -> BaseAgent:
        if agent_id not in self._agents:
            raise KeyError(f"Unknown agent_id: {agent_id}")
        return self._agents[agent_id]

    def has(self, agent_id: str) -> bool:
        return agent_id in self._agents

    def list_ids(self) -> List[str]:
        return list(self._agents.keys())

    def list_definitions(self) -> List[AgentDefinition]:
        return [agent.definition for agent in self._agents.values()]

    def by_department(self) -> Dict[str, List[AgentDefinition]]:
        grouped: Dict[str, List[AgentDefinition]] = defaultdict(list)
        for agent in self._agents.values():
            grouped[agent.definition.department].append(agent.definition)
        return dict(grouped)
