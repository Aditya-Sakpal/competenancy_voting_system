"""Offline fallback question bank.

This bank exists **only** as a graceful degradation path so the prototype stays
demonstrable when no ``ANTHROPIC_API_KEY`` is configured (e.g. CI, local demos
without billing). The production/normal path generates questions live via the
Claude API — see ``app.services.claude_service``. Each entry is a neutral,
non-partisan civic item with a single objectively correct answer.

When enabled, the fallback returns the next entry not already used in the
current attempt, so the same dedup guarantees still hold.
"""

from __future__ import annotations

from app.models.enums import Difficulty, Section

# correct_option is a ZERO-BASED index, matching the live-generation contract.
_BANK: dict[Section, list[dict]] = {
    Section.CIVIC_KNOWLEDGE: [
        {
            "question": "What is the primary purpose of a constitution in a democratic system?",
            "options": [
                "To establish the framework of government and define and limit its powers",
                "To list the names of every current government official",
                "To set fixed prices for goods and services",
                "To schedule national holidays for the year",
            ],
            "correct_option": 0,
            "category": "Constitution",
            "explanation": "A constitution defines the structure of government and constrains its powers, protecting rights. The other options describe administrative or economic matters not central to a constitution's purpose.",
            "learning_objective": "Understand the foundational role of a constitution.",
        },
        {
            "question": "Which branch of government is generally responsible for interpreting laws?",
            "options": ["The judiciary", "The legislature", "The executive", "The civil service"],
            "correct_option": 0,
            "category": "Judiciary",
            "explanation": "Courts (the judiciary) interpret laws and apply them to cases. The legislature makes laws, the executive enforces them, and the civil service administers programs.",
            "learning_objective": "Distinguish the core functions of the three branches of government.",
        },
        {
            "question": "What is the main function of a legislature?",
            "options": [
                "To make and amend laws",
                "To command the armed forces day to day",
                "To issue final rulings in court cases",
                "To print the national currency",
            ],
            "correct_option": 0,
            "category": "Legislature",
            "explanation": "Legislatures debate, make, and amend laws. Military command, judicial rulings, and currency issuance fall to other institutions.",
            "learning_objective": "Identify the law-making role of the legislature.",
        },
        {
            "question": "What is the general purpose of taxation by a government?",
            "options": [
                "To raise revenue to fund public services and programs",
                "To replace private savings accounts",
                "To set interest rates for commercial banks",
                "To determine election dates",
            ],
            "correct_option": 0,
            "category": "Taxation",
            "explanation": "Taxes fund public goods and services such as infrastructure, education, and health. The other options describe unrelated functions.",
            "learning_objective": "Explain why governments levy taxes.",
        },
        {
            "question": "What does the term 'separation of powers' refer to?",
            "options": [
                "Dividing government authority among distinct branches to provide checks and balances",
                "Separating citizens into voting districts",
                "Splitting the national budget evenly across regions",
                "Keeping public and private companies legally distinct",
            ],
            "correct_option": 0,
            "category": "Government structure",
            "explanation": "Separation of powers divides authority among legislative, executive, and judicial branches so each can check the others. The distractors describe unrelated concepts.",
            "learning_objective": "Understand checks and balances among branches of government.",
        },
        {
            "question": "What is typically required for a bill to become a law in many democratic systems?",
            "options": [
                "Approval by the legislature and, often, assent by the executive",
                "Approval by a single appointed official only",
                "A unanimous public referendum for every bill",
                "A ruling by the highest court",
            ],
            "correct_option": 0,
            "category": "Elections and lawmaking",
            "explanation": "Most systems require legislative passage and executive assent. Unanimous referenda and court rulings are not the standard route for ordinary legislation.",
            "learning_objective": "Describe the general path of a bill into law.",
        },
        {
            "question": "What is the primary aim of labour protection laws?",
            "options": [
                "To set baseline standards for working conditions, safety, and fair treatment",
                "To guarantee that all businesses earn the same profit",
                "To fix the retail prices of consumer goods",
                "To assign citizens to specific occupations",
            ],
            "correct_option": 0,
            "category": "Labour laws",
            "explanation": "Labour laws establish minimum standards protecting workers. The other options misstate their purpose.",
            "learning_objective": "Understand the purpose of labour regulation.",
        },
        {
            "question": "What does 'public finance' primarily concern?",
            "options": [
                "How governments raise, allocate, and spend public funds",
                "How individuals choose personal investments",
                "How private firms price their products",
                "How courts schedule their cases",
            ],
            "correct_option": 0,
            "category": "Public finance",
            "explanation": "Public finance studies government revenue, expenditure, and budgeting. The distractors concern private or unrelated activities.",
            "learning_objective": "Define the scope of public finance.",
        },
    ],
    Section.POLICY_REASONING: [
        {
            "question": "A city has a fixed transport budget and must choose between expanding bus service and building one new highway lane. Ridership data shows most residents commute by bus. Which reasoning best supports prioritizing bus expansion?",
            "options": [
                "It serves the largest share of commuters per unit of spending, maximizing benefit for the budget",
                "Highways always look more impressive to visitors",
                "Buses are newer technology than highways",
                "The decision should be made without reference to ridership data",
            ],
            "correct_option": 0,
            "category": "Infrastructure",
            "explanation": "Sound policy reasoning weighs benefit relative to cost and the population served. Prioritizing the option serving the most commuters per dollar is best supported. The other options rely on appearance, irrelevant novelty, or ignoring evidence.",
            "learning_objective": "Apply cost-benefit reasoning to a budget allocation trade-off.",
        },
        {
            "question": "A region faces rising inflation. Officials consider several responses. Which approach reflects the most careful policy reasoning?",
            "options": [
                "Evaluate trade-offs of each option using evidence about likely effects on prices and employment",
                "Pick the option that is easiest to explain regardless of effects",
                "Choose whichever option was used most recently elsewhere",
                "Avoid analysis and act on intuition alone",
            ],
            "correct_option": 0,
            "category": "Inflation",
            "explanation": "Careful policy reasoning compares the likely consequences of options using evidence. The distractors substitute convenience, imitation, or intuition for analysis.",
            "learning_objective": "Recognize evidence-based evaluation of policy trade-offs.",
        },
        {
            "question": "A government wants to improve educational outcomes with limited funds. Two programs are proposed; one has strong evidence of improving results at moderate cost, the other is untested but popular. Which choice is best supported by reasoning?",
            "options": [
                "Fund the program with strong evidence of effectiveness at moderate cost",
                "Fund the untested program because it is popular",
                "Fund neither and keep the money unspent indefinitely",
                "Split funds randomly without regard to evidence",
            ],
            "correct_option": 0,
            "category": "Education",
            "explanation": "Allocating scarce resources to the option with demonstrated effectiveness maximizes expected benefit. Popularity, indefinite delay, and random allocation are weaker bases for the decision.",
            "learning_objective": "Use evidence of effectiveness in resource allocation.",
        },
        {
            "question": "When designing a healthcare program with a fixed budget, which consideration most improves the quality of the policy decision?",
            "options": [
                "Comparing expected health benefits against costs across the options",
                "Selecting the option with the longest name",
                "Choosing based only on which option is announced first",
                "Ignoring how many people each option would reach",
            ],
            "correct_option": 0,
            "category": "Healthcare",
            "explanation": "Comparing benefits to costs and reach is central to sound policy design. The distractors are irrelevant or ignore key information.",
            "learning_objective": "Apply benefit-cost comparison to healthcare policy.",
        },
        {
            "question": "A town must reduce emissions while protecting local employment. Which reasoning best balances these goals?",
            "options": [
                "Identify measures that cut emissions while supporting affected workers' transition",
                "Ignore employment effects entirely",
                "Ignore emissions and focus only on appearances",
                "Choose the option that requires no measurement of outcomes",
            ],
            "correct_option": 0,
            "category": "Environment",
            "explanation": "Balancing competing goals requires measures that address both emissions and employment. The distractors ignore one goal or avoid measuring outcomes.",
            "learning_objective": "Balance competing policy objectives with evidence.",
        },
        {
            "question": "A budget surplus could fund several priorities. Which step most strengthens the decision process?",
            "options": [
                "Rank options by expected public benefit relative to cost",
                "Spend on whichever option has the loudest advocates",
                "Decide by alphabetical order of the proposals",
                "Defer indefinitely to avoid any decision",
            ],
            "correct_option": 0,
            "category": "Budget allocation",
            "explanation": "Ranking by benefit-to-cost grounds the decision in expected value. Advocacy volume, alphabetical order, and indefinite deferral are not sound bases.",
            "learning_objective": "Prioritize spending using benefit-cost ranking.",
        },
    ],
    Section.CRITICAL_THINKING: [
        {
            "question": "An online article makes a strong claim but cites no sources and is published anonymously. What is the most appropriate critical-thinking response?",
            "options": [
                "Seek corroboration from independent, identifiable, reliable sources before accepting it",
                "Accept it immediately because it is written confidently",
                "Reject all online information as a rule",
                "Share it widely before checking anything",
            ],
            "correct_option": 0,
            "category": "Source evaluation",
            "explanation": "Unsourced, anonymous claims warrant verification against reliable sources. Confidence is not evidence; blanket rejection and uncritical sharing are both poor responses.",
            "learning_objective": "Evaluate source credibility before accepting claims.",
        },
        {
            "question": "A graph shows a line rising sharply, but the vertical axis starts at 90 rather than 0 and covers only a small range. What should a careful reader conclude?",
            "options": [
                "The truncated axis may exaggerate the visual change, so examine the actual values",
                "The change must be enormous because the line looks steep",
                "Graphs can never be misleading",
                "The data is automatically false",
            ],
            "correct_option": 0,
            "category": "Statistical interpretation",
            "explanation": "A truncated axis can visually exaggerate small changes; the reader should check the real numbers. Steepness alone is not proof, and the chart is neither inherently trustworthy nor automatically false.",
            "learning_objective": "Interpret charts critically, accounting for axis scaling.",
        },
        {
            "question": "Which statement is an opinion rather than a verifiable fact?",
            "options": [
                "This policy is the most beautiful idea anyone has ever proposed",
                "The report was published last year",
                "The committee has twelve members",
                "The budget increased compared to the previous period",
            ],
            "correct_option": 0,
            "category": "Fact vs opinion",
            "explanation": "A claim about something being 'the most beautiful idea' expresses a subjective judgment. The other statements are factual and can be checked.",
            "learning_objective": "Distinguish fact from opinion.",
        },
        {
            "question": "Someone argues: 'We should reject this proposal because the person who suggested it is unpopular.' Which logical fallacy is this?",
            "options": [
                "Ad hominem — attacking the person instead of the argument",
                "A valid evaluation of the proposal's merits",
                "A statistical sampling error",
                "An appeal to verifiable evidence",
            ],
            "correct_option": 0,
            "category": "Logical fallacies",
            "explanation": "Rejecting an idea because of who proposed it is an ad hominem fallacy. It does not address the proposal's actual merits and is not evidence-based reasoning.",
            "learning_objective": "Identify the ad hominem fallacy.",
        },
        {
            "question": "Two studies reach opposite conclusions on a question. One surveyed 50 self-selected volunteers; the other used a large, randomly selected sample. Which is generally more reliable, and why?",
            "options": [
                "The large random sample, because random selection reduces bias and improves representativeness",
                "The small volunteer survey, because smaller studies are simpler",
                "Neither, because all studies are equally reliable",
                "Whichever was published more recently, regardless of method",
            ],
            "correct_option": 0,
            "category": "Evidence-based reasoning",
            "explanation": "Random, large samples are generally more representative and less biased than small, self-selected ones. Simplicity, recency, and assumed equality are not sound reliability criteria.",
            "learning_objective": "Assess study reliability using sampling method.",
        },
        {
            "question": "A headline states a dramatic conclusion, but the article's own data only weakly supports it. What is the best critical-thinking response?",
            "options": [
                "Judge the claim by the strength of the underlying evidence, not the headline",
                "Trust the headline because headlines summarize accurately",
                "Assume the data is irrelevant to the claim",
                "Accept the conclusion because it is dramatic",
            ],
            "correct_option": 0,
            "category": "Misinformation detection",
            "explanation": "Headlines can overstate findings; the evidence in the body should govern the conclusion. The distractors over-trust the headline or ignore the evidence.",
            "learning_objective": "Match conclusions to the strength of supporting evidence.",
        },
    ],
}


def offline_question(section: Section, difficulty: Difficulty, used_hashes: set[str]) -> dict:
    """Return the next unused offline question for ``section`` as a dict.

    The returned dict matches the :class:`GeneratedQuestion` contract. The
    requested ``difficulty`` is stamped onto the item so adaptive scoring still
    works. ``used_hashes`` holds normalized content hashes already used in the
    attempt; entries matching them are skipped.
    """
    from app.ai.text_utils import content_hash  # local import avoids a cycle

    bank = _BANK[section]
    for item in bank:
        if content_hash(item["question"]) not in used_hashes:
            return {**item, "difficulty": difficulty.value}

    # Bank exhausted — synthesize a clearly-labelled variant so generation never
    # blocks. (In practice the bank comfortably exceeds the 5 questions needed.)
    index = len(used_hashes) + 1
    base = bank[index % len(bank)]
    return {
        **base,
        "question": f"(Variant {index}) {base['question']}",
        "difficulty": difficulty.value,
    }
