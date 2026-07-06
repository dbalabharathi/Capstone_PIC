"""
Skill registry — reads SKILL.md manifests and provides a structured index.
Used by load_skill_context to serve progressive disclosure on demand.
"""
from __future__ import annotations

from pathlib import Path

SKILLS_DIR = Path(__file__).parent
SKILL_NAMES = [
    "launch_discovery",
    "spec_extraction",
    "review_analysis",
    "competitive_analysis",
    "report_generation",
]


def load_skill_md(skill_name: str) -> str:
    """Read and return the SKILL.md for a named skill."""
    path = SKILLS_DIR / skill_name / "SKILL.md"
    if not path.exists():
        raise FileNotFoundError(f"No SKILL.md found for '{skill_name}' at {path}")
    return path.read_text(encoding="utf-8")


def list_skills() -> list[dict]:
    """
    Return a lightweight manifest of all skills.
    Each entry has 'name' and the first non-heading line as 'description'.
    """
    manifests = []
    for name in SKILL_NAMES:
        try:
            md = load_skill_md(name)
            description = _extract_description(md)
        except FileNotFoundError:
            description = "(no SKILL.md found)"
        manifests.append({"name": name, "description": description})
    return manifests


def _extract_description(md: str) -> str:
    """Return the first non-empty, non-heading line after the H1."""
    found_h1 = False
    for line in md.splitlines():
        if line.startswith("# "):
            found_h1 = True
            continue
        if found_h1 and line.strip() and not line.startswith("#"):
            return line.strip()
    return ""
