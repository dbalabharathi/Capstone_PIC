"""
ADK tool: load_skill_context
Implements progressive disclosure — agents load full execution detail on demand
instead of having it baked into a long system prompt.
"""
import json

from skills.registry import load_skill_md, list_skills as _list_skills


def load_skill_context(skill_name: str) -> str:
    """
    Load the full execution context (SKILL.md) for a named skill.

    Call this FIRST before executing any task. It returns workflow steps,
    tool guidance, output schema, and quality rules for the requested skill,
    keeping the agent system prompt lean until context is actually needed.

    Args:
        skill_name: One of: launch_discovery, spec_extraction, review_analysis,
                    competitive_analysis, report_generation.
                    Pass "list" to see all available skills and their descriptions.

    Returns:
        Full SKILL.md content, or a JSON list of available skills when
        skill_name is "list", or an error string if the skill is not found.
    """
    if skill_name.strip().lower() == "list":
        return json.dumps(_list_skills(), indent=2)
    try:
        return load_skill_md(skill_name)
    except FileNotFoundError as exc:
        return (
            f"ERROR: {exc}. "
            "Call load_skill_context('list') to see available skills."
        )
