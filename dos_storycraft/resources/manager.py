"""Hardware-aware resource profiler, render queue, and quality tier manager."""

from __future__ import annotations

import ctypes
import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List

from dos_storycraft.core.models import QUALITY_PRESETS, QualityPresetConfig, QualityTier


@dataclass
class SystemResources:
    cpu_cores: int
    total_ram_mb: int
    available_ram_mb: int
    disk_free_gb: float
    has_gpu_accelerator: bool
    recommended_tier: QualityTier
    max_render_workers: int


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def inspect_system_resources(workspace_path: str | Path = ".") -> SystemResources:
    cpu_cores = os.cpu_count() or 4
    total_ram_mb = 8192
    avail_ram_mb = 2048
    if os.name == "nt":
        try:
            stat = _MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                total_ram_mb = int(stat.ullTotalPhys / (1024 * 1024))
                avail_ram_mb = int(stat.ullAvailPhys / (1024 * 1024))
        except Exception:
            pass
    else:
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                lines = f.read()
            for line in lines.splitlines():
                if line.startswith("MemTotal:"):
                    total_ram_mb = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    avail_ram_mb = int(line.split()[1]) // 1024
        except Exception:
            pass

    usage = shutil.disk_usage(str(workspace_path))
    disk_free_gb = round(usage.free / (1024 ** 3), 2)

    # Conservative policy for 8GB RAM laptops
    max_workers = 1 if avail_ram_mb < 1500 or total_ram_mb <= 8500 else min(2, max(1, cpu_cores // 2))
    recommended = QualityTier.STANDARD if total_ram_mb >= 7500 else QualityTier.PREVIEW

    return SystemResources(
        cpu_cores=cpu_cores,
        total_ram_mb=total_ram_mb,
        available_ram_mb=avail_ram_mb,
        disk_free_gb=disk_free_gb,
        has_gpu_accelerator=False,
        recommended_tier=recommended,
        max_render_workers=max_workers,
    )


@dataclass
class RenderJob:
    job_id: str
    title: str
    status: str = "queued"
    progress: float = 0.0
    detail: str = ""


class ResourceManager:
    """Controls render concurrency, quality presets, and render queue telemetry."""

    def __init__(self, workspace_path: str | Path = ".") -> None:
        self.workspace_path = Path(workspace_path)
        self._lock = threading.Lock()
        self.queue: Dict[str, RenderJob] = {}

    def profile(self) -> SystemResources:
        return inspect_system_resources(self.workspace_path)

    def get_preset(self, tier: QualityTier) -> QualityPresetConfig:
        return QUALITY_PRESETS[tier]

    def effective_concurrency(self, tier: QualityTier) -> int:
        prof = self.profile()
        preset = self.get_preset(tier)
        return max(1, min(prof.max_render_workers, preset.max_concurrent_renders))

    def enqueue(self, job_id: str, title: str) -> RenderJob:
        with self._lock:
            job = RenderJob(job_id=job_id, title=title, status="queued", progress=0.0)
            self.queue[job_id] = job
            return job

    def update_job(self, job_id: str, status: str, progress: float, detail: str = "") -> None:
        with self._lock:
            if job_id in self.queue:
                self.queue[job_id].status = status
                self.queue[job_id].progress = progress
                self.queue[job_id].detail = detail

    def run_throttled(self, items: List[Any], worker_fn: Callable[[Any], Any], tier: QualityTier) -> List[Any]:
        workers = self.effective_concurrency(tier)
        if workers <= 1 or len(items) <= 1:
            return [worker_fn(x) for x in items]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(worker_fn, items))

    def snapshot(self) -> Dict[str, Any]:
        p = self.profile()
        return {
            "cpu_cores": p.cpu_cores,
            "total_ram_mb": p.total_ram_mb,
            "available_ram_mb": p.available_ram_mb,
            "disk_free_gb": p.disk_free_gb,
            "recommended_tier": p.recommended_tier.value,
            "max_render_workers": p.max_render_workers,
            "queue": [
                {
                    "job_id": j.job_id,
                    "title": j.title,
                    "status": j.status,
                    "progress": j.progress,
                    "detail": j.detail,
                }
                for j in self.queue.values()
            ],
        }
