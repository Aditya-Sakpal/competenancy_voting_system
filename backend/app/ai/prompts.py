"""Prompt engineering for civic-competency question generation.

The prompts are designed so Claude:

* returns **valid JSON only** (no prose, no markdown fences),
* produces exactly one objectively correct answer with three plausible
  distractors,
* avoids political bias, partisan framing, and culture-specific assumptions,
* never repeats a question already produced in the same attempt (an explicit
  exclusion list is injected), and
* stays scoped to the requested section, difficulty, and category.

``DEFAULT_PROMPT_VERSIONS`` seeds the ``prompt_versions`` table so the admin
panel can display and evolve prompt history.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import Difficulty, Section

# A single, shared system prompt enforces the global generation contract.
SYSTEM_PROMPT = """\
You are an expert psychometric item writer creating questions for a NON-PARTISAN, \
educational civic-competency assessment used purely for research and learning.

Hard requirements for every question you write:
1. Output VALID JSON ONLY. No markdown, no code fences, no commentary before or after.
2. Exactly four answer options. Exactly one is objectively, defensibly correct; the \
other three are plausible but clearly incorrect to an informed reader.
3. `correct_option` is the ZERO-BASED index (0, 1, 2, or 3) of the correct option.
4. Political neutrality: never favor a political party, ideology, candidate, or \
movement. Do not use partisan or emotionally loaded language. Test understanding of \
how institutions and concepts work, not opinions about them.
5. No culture-, country-, or region-specific assumptions. Use general civic and \
governance concepts that hold across democratic systems. Avoid jargon tied to one \
nation's specific statutes, agencies, or current office-holders.
6. The question must be self-contained and unambiguous, with a single best answer that \
does not depend on opinion, current events, or unstated context.
7. Keep reading level appropriate and the wording concise.
8. The `explanation` must justify why the correct option is right AND briefly why the \
distractors are wrong.
9. The `learning_objective` states the civic competency the item measures.

Return a JSON object with exactly these keys:
{
  "question": string,
  "options": [string, string, string, string],
  "correct_option": integer (0-3),
  "difficulty": "easy" | "medium" | "hard" | "expert",
  "category": string,
  "explanation": string,
  "learning_objective": string
}
"""

# Per-section focus areas injected into the user prompt.
SECTION_FOCUS: dict[Section, str] = {
    Section.CIVIC_KNOWLEDGE: (
        "fundamental civic knowledge — constitutional principles, rights and duties, "
        "the judiciary, the legislature, the executive, elections, the general structure "
        "of government, taxation, labour protections, agriculture policy basics, "
        "environmental governance, and public finance. Frame items around how these "
        "institutions and concepts work in general democratic systems."
    ),
    Section.POLICY_REASONING: (
        "policy reasoning. Present a realistic, neutral public-policy scenario (e.g. "
        "budget allocation, healthcare, education, infrastructure, environment, inflation, "
        "or employment) and ask which course of action or trade-off analysis is best "
        "supported by sound reasoning. Exactly one option should be the best-reasoned "
        "answer; the other three should be plausible but weaker. The explanation must "
        "describe why the best answer is preferred over the alternatives."
    ),
    Section.CRITICAL_THINKING: (
        "critical thinking and information literacy — evaluating source credibility, "
        "detecting misinformation, evidence-based reasoning, interpreting statistics and "
        "charts described in text, identifying logical fallacies, and distinguishing fact "
        "from opinion. Items should require reasoning about information quality, not recall."
    ),
}

# Difficulty calibration guidance.
DIFFICULTY_GUIDANCE: dict[Difficulty, str] = {
    Difficulty.EASY: "Accessible to a general adult audience; tests foundational understanding.",
    Difficulty.MEDIUM: "Requires solid familiarity with the concept and some reasoning.",
    Difficulty.HARD: "Requires applying concepts to a non-obvious situation or multi-step reasoning.",
    Difficulty.EXPERT: "Demands nuanced understanding, careful distinction between close options, or synthesis.",
}

USER_PROMPT_TEMPLATE = """\
Generate ONE multiple-choice question.

Section focus: {section_focus}

Difficulty: {difficulty} — {difficulty_guidance}
Preferred category/topic: {category}

Constraints:
- Must be politically neutral and free of culture-specific assumptions.
- Exactly one objectively correct option; three plausible distractors.
- Do NOT duplicate, paraphrase, or closely resemble any of these previously used questions:
{exclusions}

Respond with the JSON object only.
"""

NO_EXCLUSIONS_PLACEHOLDER = "  (none yet — this is the first question in this area)"


@dataclass(frozen=True)
class RenderedPrompt:
    """A fully rendered system+user prompt pair ready for the Claude API."""

    system: str
    user: str


def render_prompt(
    section: Section,
    difficulty: Difficulty,
    category: str | None,
    exclusions: list[str],
    system_prompt: str = SYSTEM_PROMPT,
    user_template: str = USER_PROMPT_TEMPLATE,
) -> RenderedPrompt:
    """Render the system and user prompts for one generation request."""
    if exclusions:
        exclusion_block = "\n".join(f"  - {text}" for text in exclusions[:30])
    else:
        exclusion_block = NO_EXCLUSIONS_PLACEHOLDER

    user = user_template.format(
        section_focus=SECTION_FOCUS[section],
        difficulty=difficulty.value,
        difficulty_guidance=DIFFICULTY_GUIDANCE[difficulty],
        category=category or "select an appropriate neutral topic within the section focus",
        exclusions=exclusion_block,
    )
    return RenderedPrompt(system=system_prompt, user=user)


def default_prompt_versions() -> list[dict]:
    """Return seed data for the ``prompt_versions`` table.

    One generic active template plus a per-section note, so the admin panel has
    a populated version history out of the box.
    """
    versions: list[dict] = [
        {
            "name": "civic-competency-generic",
            "section": None,
            "version": 1,
            "system_prompt": SYSTEM_PROMPT,
            "user_prompt_template": USER_PROMPT_TEMPLATE,
            "is_active": True,
            "notes": "Initial generic template used for all three sections.",
        }
    ]
    return versions
