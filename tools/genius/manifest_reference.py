# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""One electrical definition for two projects.

A project may build on the hardware of another project of this repository instead of copying it:

    hardware_from: ../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter

Its buses, components, externals and links are then read from that project's nanokit.yaml. Everything else
(name, category, status, summary, firmware targets, documents) stays its own. The generator, the academic
package tool and the source index all resolve the reference through this module, so they cannot disagree.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

MANIFEST_NAME = "nanokit.yaml"
SHARED_KEYS = ("buses", "components", "externals", "links")


def resolve(folder: Path, manifest: dict[str, Any]) -> tuple[dict[str, Any], list[Path], list[str]]:
    """Returns the manifest with the shared hardware filled in, the extra files it was read from, and errors."""
    reference = manifest.get("hardware_from")
    if not reference:
        return manifest, [], []
    source = (folder / str(reference)).resolve() / MANIFEST_NAME
    if not source.is_file():
        return manifest, [], [f"hardware_from: {str(reference)!r} holds no {MANIFEST_NAME}."]
    with source.open(encoding="utf-8") as handle:
        shared = yaml.safe_load(handle) or {}
    errors: list[str] = []
    if shared.get("hardware_from"):
        errors.append("hardware_from must name a project that describes its own hardware, not another reference.")
    merged = dict(manifest)
    for key in SHARED_KEYS:
        if manifest.get(key):
            errors.append(f"`{key}` comes from the project named in hardware_from; remove it from this manifest.")
        elif shared.get(key) is not None:
            merged[key] = shared[key]
    return merged, [source], errors


def sources_folder(project: Path, firmware: dict[str, Any]) -> Path:
    """Folder that holds src/ and include/ of a firmware target.

    Normally that is the target's own folder (`path`). A target whose platformio.ini only points at the
    sources of another project names that folder in `sources`, relative to the project.
    """
    return (project / str(firmware.get("sources") or firmware.get("path") or ".")).resolve()
