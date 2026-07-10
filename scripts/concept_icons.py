"""Load the canonical concept-icon registry and its self-contained SVG assets."""

from __future__ import annotations

from pathlib import Path

from help_yaml import safe_load

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "concept-icons.yaml"


def load_concept_icons(path: Path | None = None) -> list[dict]:
    registry_path = path or REGISTRY_PATH
    if not registry_path.exists():
        raise ValueError("concept-icons.yaml missing")
    data = safe_load(registry_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not isinstance(data.get("icons"), list):
        raise ValueError("concept-icons.yaml must contain an icons list")
    icons = data["icons"]
    if not all(isinstance(icon, dict) for icon in icons):
        raise ValueError("concept-icons.yaml icons must be mappings")
    return icons


def icon_assets_for_pack(icons: list[dict]) -> list[dict]:
    assets: list[dict] = []
    seen: set[str] = set()
    for icon in icons:
        asset_ref = str(icon.get("webAsset", ""))
        path_text = asset_ref.partition("#")[0]
        if not path_text or path_text in seen:
            continue
        seen.add(path_text)
        asset_path = ROOT / path_text
        assets.append(
            {
                "path": path_text,
                "mediaType": "image/svg+xml",
                "svg": asset_path.read_text(encoding="utf-8"),
            }
        )
    return assets
