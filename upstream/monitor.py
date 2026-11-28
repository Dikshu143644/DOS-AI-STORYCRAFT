"""Upstream repository monitor for DOS AI STORYCRAFT (pinned_manual_review policy)."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

UPSTREAM_DIR = Path(__file__).resolve().parent


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing upstream registry file: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}")
    return data


def load_repositories(upstream_dir: Path | str | None = None) -> Dict[str, Any]:
    base = Path(upstream_dir) if upstream_dir else UPSTREAM_DIR
    return _load_yaml(base / "repositories.yaml")


def load_versions(upstream_dir: Path | str | None = None) -> Dict[str, Any]:
    base = Path(upstream_dir) if upstream_dir else UPSTREAM_DIR
    return _load_yaml(base / "versions.yaml")


def load_licenses(upstream_dir: Path | str | None = None) -> Dict[str, Any]:
    base = Path(upstream_dir) if upstream_dir else UPSTREAM_DIR
    return _load_yaml(base / "licenses.yaml")


def _gh_api_json(endpoint: str, timeout_sec: int = 15) -> Optional[Dict[str, Any]]:
    """Query GitHub API via authenticated `gh api`; returns None if unavailable or failed."""
    try:
        proc = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        parsed = json.loads(proc.stdout)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _fetch_live_github_head(slug: str, branch: str) -> Dict[str, Optional[str]]:
    """Fetch latest commit SHA (12-char) and latest release tag using `gh api`."""
    commit_data = _gh_api_json(f"repos/{slug}/commits/{branch}")
    latest_sha: Optional[str] = None
    latest_date: Optional[str] = None
    if commit_data and isinstance(commit_data.get("sha"), str):
        latest_sha = commit_data["sha"][:12]
        commit_obj = commit_data.get("commit") or {}
        committer = commit_obj.get("committer") or commit_obj.get("author") or {}
        if isinstance(committer, dict):
            latest_date = committer.get("date")

    rel_data = _gh_api_json(f"repos/{slug}/releases/latest")
    latest_release: Optional[str] = None
    if rel_data and isinstance(rel_data.get("tag_name"), str):
        latest_release = rel_data["tag_name"]

    return {
        "latest_sha": latest_sha,
        "latest_date": latest_date,
        "latest_release": latest_release,
    }


def inspect_upstream_changes(
    check_network: bool = False,
    upstream_dir: Path | str | None = None,
    output_path: Path | str | None = None,
) -> Dict[str, Any]:
    """Compare pinned upstream refs/releases against registry or live GitHub metadata.

    Never overwrites pinned YAML files automatically; enforces `pinned_manual_review`.
    When changes or pending manual reviews are detected, emits `upstream_review_tasks.json`.
    """
    base = Path(upstream_dir) if upstream_dir else UPSTREAM_DIR
    repos_doc = load_repositories(base)
    versions_doc = load_versions(base)
    licenses_doc = load_licenses(base)

    repos = repos_doc.get("repositories", {})
    versions = versions_doc.get("versions", {})
    licenses = licenses_doc.get("licenses", {})

    tasks: List[Dict[str, Any]] = []
    tools_checked: List[Dict[str, Any]] = []
    network_errors: List[str] = []

    for tool_id, repo in repos.items():
        ver = versions.get(tool_id, {})
        lic = licenses.get(tool_id, {})

        pinned_sha = ver.get("pinned_upstream_ref")
        pinned_release = ver.get("latest_release_observed")
        repo_sha = repo.get("latest_inspected_sha")
        repo_release = repo.get("latest_release")
        local_version = ver.get("local_installed_version")
        update_flag = bool(ver.get("update_available", False))
        review_flag = bool(ver.get("review_required", False))

        observed_sha = repo_sha
        observed_release = repo_release
        network_checked = False

        if check_network:
            slug = str(repo.get("slug", ""))
            branch = str(repo.get("default_branch", "main"))
            live = _fetch_live_github_head(slug, branch)
            if live["latest_sha"] is not None:
                observed_sha = live["latest_sha"]
                network_checked = True
            else:
                network_errors.append(f"{tool_id}: failed to fetch commits for {slug}@{branch}")
            if live["latest_release"] is not None:
                observed_release = live["latest_release"]

        reasons: List[str] = []
        if pinned_sha != observed_sha:
            reasons.append(f"commit_drift ({pinned_sha} -> {observed_sha})")
        if pinned_release != observed_release:
            reasons.append(f"release_drift ({pinned_release} -> {observed_release})")
        if update_flag or review_flag:
            reasons.append("pinned_local_update_review_pending")
        if not lic:
            reasons.append("missing_license_entry")

        has_change = len(reasons) > 0
        tool_record = {
            "tool_id": tool_id,
            "name": repo.get("name"),
            "slug": repo.get("slug"),
            "sync_policy": repo.get("sync_policy", "pinned_manual_review"),
            "pinned_upstream_ref": pinned_sha,
            "observed_sha": observed_sha,
            "pinned_release": pinned_release,
            "observed_release": observed_release,
            "local_installed_version": local_version,
            "spdx_license": lic.get("spdx_license"),
            "network_checked": network_checked,
            "change_detected": has_change,
            "reasons": reasons,
        }
        tools_checked.append(tool_record)

        if has_change:
            tasks.append(
                {
                    "tool_id": tool_id,
                    "name": repo.get("name"),
                    "sync_policy": repo.get("sync_policy", "pinned_manual_review"),
                    "action": "manual_review_required",
                    "reasons": reasons,
                    "pinned_upstream_ref": pinned_sha,
                    "observed_sha": observed_sha,
                    "pinned_release": pinned_release,
                    "observed_release": observed_release,
                    "local_installed_version": local_version,
                    "github_url": repo.get("github_url"),
                    "primary_upstream_url": repo.get("primary_upstream_url"),
                }
            )

    tasks_path = Path(output_path) if output_path else (base / "upstream_review_tasks.json")
    emitted_file: Optional[str] = None
    report = {
        "checked_at": _utc_now_iso(),
        "check_network": check_network,
        "sync_policy": repos_doc.get("default_sync_policy", "pinned_manual_review"),
        "total_tools": len(repos),
        "changes_detected": len(tasks),
        "network_errors": network_errors,
        "tasks": tasks,
    }
    if tasks:
        tasks_path.parent.mkdir(parents=True, exist_ok=True)
        tasks_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        emitted_file = str(tasks_path)

    return {
        **report,
        "tasks_file": emitted_file,
        "tools": tools_checked,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect DOS AI STORYCRAFT upstream tool repositories.")
    parser.add_argument(
        "--check-network",
        action="store_true",
        help="Query live GitHub API via `gh api` without modifying pinned YAML files.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output path for upstream_review_tasks.json.",
    )
    args = parser.parse_args()
    result = inspect_upstream_changes(check_network=args.check_network, output_path=args.output)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
