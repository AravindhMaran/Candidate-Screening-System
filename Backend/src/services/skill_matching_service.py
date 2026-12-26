"""Compares a resume with the skills an opening asks for."""

import re
from dataclasses import dataclass

EMAILS_AND_LINKS = re.compile(
    r"\S+@\S+|(?:https?://|www\.)\S+|\S+\.(?:com|in|org|net|io)/\S+", re.I
)


@dataclass(frozen=True)
class WantedSkill:
    name: str
    aliases: tuple[str, ...]
    is_required: bool


@dataclass(frozen=True)
class SkillResult:
    name: str
    is_required: bool
    is_found: bool


@dataclass(frozen=True)
class MatchResult:
    skills: list[SkillResult]
    match_percent: int
    is_matched: bool


def match_skills(
    wanted: list[WantedSkill], resume_text: str, resume_skills: list[str], min_match_percent: int
) -> MatchResult:
    # An address such as linkedin.com/in/react-fan says nothing about skills.
    text = EMAILS_AND_LINKS.sub(" ", resume_text)
    listed = "\n".join(resume_skills)
    results = [
        SkillResult(
            skill.name,
            skill.is_required,
            any(is_mentioned(name, text, listed) for name in (skill.name, *skill.aliases)),
        )
        for skill in wanted
    ]
    found = sum(result.is_found for result in results)
    has_required = all(result.is_found for result in results if result.is_required)
    return MatchResult(
        skills=results,
        # Rounded down, so 66.7% is never shown as reaching a minimum of 67%.
        match_percent=found * 100 // len(results) if results else 0,
        is_matched=bool(results)
        and has_required
        and found * 100 >= min_match_percent * len(results),
    )


def is_mentioned(name: str, text: str, listed_skills: str) -> bool:
    """Whether a skill name appears as a whole word.

    `listed_skills` is the Technical Skills section, with one skill on each line.
    """
    words = r"[\s-]+".join(re.escape(word) for word in name.split())
    # Not part of a longer name: "Java" in "JavaScript", "C" in "C++" or "JS" in "Node.js".
    pattern = rf"(?<![\w.]){words}(?![\w+#]|\.\w)"
    if len(name) <= 2 and name.isalpha():
        # "C", "R" and "Go" are too easy to find by accident anywhere else.
        return re.search(rf"(?<![&-]){pattern}(?![&-])", listed_skills, re.I) is not None
    return re.search(pattern, f"{listed_skills}\n{text}", re.I) is not None
