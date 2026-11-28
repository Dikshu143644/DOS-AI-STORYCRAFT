"""Base contract, shared helpers, and registry for DOS AI STORYCRAFT tool adapters."""

from __future__ import annotations

import contextlib
import http.server
import importlib.util
import json
import os
import re
import shutil
import socketserver
import subprocess
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence

INTEGRATIONS_ROOT = Path(__file__).resolve().parent
WEB_RUNTIME_DIR = INTEGRATIONS_ROOT / "_web_runtime"
WEB_NODE_MODULES = WEB_RUNTIME_DIR / "node_modules"


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


def probe_binary(
    candidates: Sequence[str],
    windows_paths: Sequence[Path | str] = (),
) -> Optional[Path]:
    """Find an executable on PATH or at known Windows installation paths."""
    for name in candidates:
        found = shutil.which(name)
        if found:
            p = Path(found)
            if p.exists():
                return p
    for wp in windows_paths:
        p = Path(wp)
        if p.exists():
            return p
    return None


def probe_python_package(package_name: str) -> bool:
    """Return True if a Python module/package is importable."""
    try:
        return importlib.util.find_spec(package_name) is not None
    except Exception:
        return False


def python_package_version(package_name: str) -> Optional[str]:
    """Retrieve installed Python package version via importlib.metadata or __version__."""
    try:
        from importlib import metadata

        return metadata.version(package_name)
    except Exception:
        pass
    try:
        mod = __import__(package_name)
        ver = getattr(mod, "__version__", None)
        return str(ver) if ver else None
    except Exception:
        return None


def read_cli_version(
    executable: Path | str,
    args: Sequence[str] = ("--version",),
    pattern: str = r"(\d+\.\d+(?:\.\d+)*)",
    timeout_sec: int = 10,
) -> Optional[str]:
    """Run an executable with version flags and extract the version string."""
    try:
        proc = subprocess.run(
            [str(executable), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if not combined:
            return None
        first_line = combined.splitlines()[0].strip()
        m = re.search(pattern, combined)
        return m.group(1) if m else first_line[:64]
    except Exception:
        return None


def web_package_info(npm_name: str) -> Dict[str, Any]:
    """Inspect a local NPM package inside integrations/_web_runtime/node_modules."""
    pkg_dir = WEB_NODE_MODULES.joinpath(*npm_name.split("/"))
    pkg_json = pkg_dir / "package.json"
    if not pkg_json.exists():
        return {"installed": False, "name": npm_name, "version": None, "path": str(pkg_dir)}
    try:
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
        return {
            "installed": True,
            "name": data.get("name", npm_name),
            "version": data.get("version"),
            "path": str(pkg_dir),
            "main": data.get("main"),
            "module": data.get("module"),
        }
    except Exception as exc:
        return {"installed": False, "name": npm_name, "version": None, "path": str(pkg_dir), "error": str(exc)}


def find_chromium_executable() -> Optional[Path]:
    """Locate Playwright Chromium / Headless Shell or system Chrome/Edge."""
    try:
        from dos_storycraft.integrations.web_motion_adapter import find_chromium_exe

        found = find_chromium_exe()
        if found and found.exists():
            return found
    except Exception:
        pass
    return probe_binary(
        ["chrome", "chromium", "msedge"],
        [
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ],
    )


@contextlib.contextmanager
def serve_directory(root_dir: Path) -> Iterator[int]:
    """Serve a local directory over 127.0.0.1 on an ephemeral port for Playwright."""
    resolved = root_dir.resolve()

    class _QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(resolved), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return None

    class _ReusableTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    server = _ReusableTCPServer(("127.0.0.1", 0), _QuietHandler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port
    finally:
        server.shutdown()
        server.server_close()


class ToolAdapter(ABC):
    """Unified contract for all 16 DOS AI STORYCRAFT tool integration adapters."""

    tool_id: str = "base"
    name: str = "Base Tool Adapter"
    category: str = "generic"
    description: str = ""

    def __init__(self) -> None:
        self.logs: List[Dict[str, Any]] = []

    def record_log(self, level: str, event: str, message: str, **details: Any) -> Dict[str, Any]:
        """Append a structured log record to self.logs and return it."""
        entry: Dict[str, Any] = {
            "timestamp": utc_now_iso(),
            "tool_id": self.tool_id,
            "level": level.upper(),
            "event": event,
            "message": message,
        }
        if details:
            entry["details"] = details
        self.logs.append(entry)
        return entry

    def clear_logs(self) -> None:
        """Clear accumulated execution logs."""
        self.logs.clear()

    @abstractmethod
    def detect(self) -> Dict[str, Any]:
        """Detect whether the software/runtime is installed locally."""

    @abstractmethod
    def version(self) -> Optional[str]:
        """Identify the installed software/runtime version, or None if unavailable."""

    @abstractmethod
    def check_dependencies(self) -> Dict[str, Any]:
        """Check required runtime, library, or CLI dependencies."""

    @abstractmethod
    def validate_environment(self) -> Dict[str, Any]:
        """Validate full readiness of the environment for this tool."""

    @abstractmethod
    def operations(self) -> List[str]:
        """Return the list of supported operation names for execute()."""

    @abstractmethod
    def execute(
        self,
        operation: str,
        payload: Dict[str, Any],
        output_dir: Path | str,
    ) -> Dict[str, Any]:
        """Execute a named operation with structured input payload and output directory."""

    def _prepare_output_dir(self, output_dir: Path | str) -> Path:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        return out

    def _validate_operation(self, operation: str) -> Optional[Dict[str, Any]]:
        supported = self.operations()
        if operation not in supported:
            msg = f"Unsupported operation '{operation}' for '{self.tool_id}'. Supported: {supported}"
            return self._fail(operation, ValueError(msg), execution_mode="invalid_operation")
        return None

    def _succeed(
        self,
        operation: str,
        execution_mode: str,
        outputs: Dict[str, Any],
        artifacts: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.record_log(
            "INFO",
            "execute_success",
            f"{self.tool_id}.{operation} completed ({execution_mode})",
            artifacts=artifacts or [],
        )
        return {
            "ok": True,
            "tool_id": self.tool_id,
            "name": self.name,
            "operation": operation,
            "execution_mode": execution_mode,
            "version": self.version(),
            "outputs": outputs,
            "artifacts": artifacts or [],
            "metadata": metadata or {},
            "error": None,
            "logs": list(self.logs[-10:]),
        }

    def _fail(
        self,
        operation: str,
        exc: Exception | str,
        execution_mode: str = "error",
        outputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        err_str = f"{type(exc).__name__}: {exc}" if isinstance(exc, Exception) else str(exc)
        self.record_log("ERROR", "execute_error", err_str, operation=operation)
        return {
            "ok": False,
            "tool_id": self.tool_id,
            "name": self.name,
            "operation": operation,
            "execution_mode": execution_mode,
            "version": self.version(),
            "outputs": outputs or {},
            "artifacts": [],
            "metadata": {},
            "error": err_str,
            "logs": list(self.logs[-10:]),
        }


class ToolAdapterRegistry:
    """Central registry for all 16 dedicated tool integration adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[str, ToolAdapter] = {}

    def register(self, adapter: ToolAdapter) -> None:
        self._adapters[adapter.tool_id] = adapter

    def get(self, tool_id: str) -> Optional[ToolAdapter]:
        return self._adapters.get(tool_id)

    def require(self, tool_id: str) -> ToolAdapter:
        adapter = self._adapters.get(tool_id)
        if adapter is None:
            raise KeyError(f"Tool adapter '{tool_id}' is not registered.")
        return adapter

    def list_ids(self) -> List[str]:
        return sorted(self._adapters.keys())

    def all_adapters(self) -> List[ToolAdapter]:
        return [self._adapters[k] for k in self.list_ids()]

    def detect_all(self) -> Dict[str, Dict[str, Any]]:
        results: Dict[str, Dict[str, Any]] = {}
        for tid in self.list_ids():
            try:
                results[tid] = self._adapters[tid].detect()
            except Exception as exc:
                results[tid] = {
                    "tool_id": tid,
                    "installed": False,
                    "available": False,
                    "execution_mode": "error",
                    "error": str(exc),
                }
        return results

    def validate_all(self) -> Dict[str, Dict[str, Any]]:
        results: Dict[str, Dict[str, Any]] = {}
        for tid in self.list_ids():
            try:
                results[tid] = self._adapters[tid].validate_environment()
            except Exception as exc:
                results[tid] = {
                    "tool_id": tid,
                    "valid": False,
                    "execution_mode": "error",
                    "errors": [str(exc)],
                }
        return results

    def summary(self) -> Dict[str, Any]:
        detected = self.detect_all()
        native = [k for k, v in detected.items() if v.get("execution_mode") == "native"]
        partial = [k for k, v in detected.items() if v.get("execution_mode") != "native" and v.get("available")]
        unavailable = [k for k, v in detected.items() if not v.get("available")]
        return {
            "total": len(detected),
            "native_count": len(native),
            "partial_count": len(partial),
            "unavailable_count": len(unavailable),
            "native_tools": native,
            "partial_tools": partial,
            "unavailable_tools": unavailable,
            "tools": detected,
        }
