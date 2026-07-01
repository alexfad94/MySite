"""Архитектура промптов ИИ-куратора."""

from src.prompts.system_prompt import build_system_prompt
from src.prompts.scenarios import SCENARIO_HINTS, detect_scenario
from src.prompts.few_shot_examples import format_few_shot_block

__all__ = [
    "build_system_prompt",
    "SCENARIO_HINTS",
    "detect_scenario",
    "format_few_shot_block",
]
