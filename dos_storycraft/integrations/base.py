"""Base contracts and registry for DOS AI STORYCRAFT software integrations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AdapterCapability(BaseModel):
    """Describes a discrete capability exposed by a software adapter."""

    name: str
    description: str = ""
    supported_formats: List[str] = Field(default_factory=list)
    native_execution: bool = True


class AdapterStatus(BaseModel):
    """Runtime availability and diagnostic probe result for a software adapter."""

    adapter_id: str
    name: str
    category: str
    available: bool
    execution_mode: str = "unavailable"  # native, fallback, project_export, unavailable
    executable_path: Optional[str] = None
    version: Optional[str] = None
    capabilities: List[AdapterCapability] = Field(default_factory=list)
    notes: str = ""


class SoftwareAdapter(ABC):
    """Abstract base class for all creative and technical software adapters."""

    adapter_id: str = "base"
    name: str = "Base Software Adapter"
    category: str = "generic"

    @abstractmethod
    def probe(self) -> AdapterStatus:
        """Inspect the local environment and return adapter availability and capabilities."""

    def is_available(self) -> bool:
        """Return True if the adapter can execute (natively or via supported fallback)."""
        return self.probe().available

    def capabilities(self) -> List[AdapterCapability]:
        """Return the capabilities exposed by this adapter."""
        return self.probe().capabilities


class AdapterRegistry:
    """Central registry for discovering, querying, and probing all software adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[str, SoftwareAdapter] = {}

    def register(self, adapter: SoftwareAdapter) -> None:
        self._adapters[adapter.adapter_id] = adapter

    def get(self, adapter_id: str) -> Optional[SoftwareAdapter]:
        return self._adapters.get(adapter_id)

    def require(self, adapter_id: str) -> SoftwareAdapter:
        adapter = self._adapters.get(adapter_id)
        if adapter is None:
            raise KeyError(f"Software adapter '{adapter_id}' is not registered")
        return adapter

    def list_ids(self) -> List[str]:
        return sorted(self._adapters.keys())

    def all_adapters(self) -> List[SoftwareAdapter]:
        return [self._adapters[k] for k in self.list_ids()]

    def probe_all(self) -> Dict[str, AdapterStatus]:
        results: Dict[str, AdapterStatus] = {}
        for aid in self.list_ids():
            try:
                results[aid] = self._adapters[aid].probe()
            except Exception as exc:
                results[aid] = AdapterStatus(
                    adapter_id=aid,
                    name=self._adapters[aid].name,
                    category=self._adapters[aid].category,
                    available=False,
                    execution_mode="unavailable",
                    notes=f"Probe failed: {exc}",
                )
        return results

    def summary(self) -> Dict[str, Any]:
        probed = self.probe_all()
        available_native = [k for k, v in probed.items() if v.available and v.execution_mode == "native"]
        available_fallback = [k for k, v in probed.items() if v.available and v.execution_mode != "native"]
        unavailable = [k for k, v in probed.items() if not v.available]
        return {
            "total": len(probed),
            "native_count": len(available_native),
            "fallback_or_export_count": len(available_fallback),
            "unavailable_count": len(unavailable),
            "native_adapters": available_native,
            "fallback_or_export_adapters": available_fallback,
            "unavailable_adapters": unavailable,
            "statuses": {k: v.model_dump() for k, v in probed.items()},
        }
