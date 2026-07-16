"""ADK agent responsible for reviewing the current study-guide draft."""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "ollama_chat/qwen2.5:3b")

reviewer_agent = Agent(
    name="reviewer_agent",
    model=LiteLlm(model=MODEL_NAME),
    description=(
        "Reviews a study-guide draft for structure, clarity, and usefulness "
        "without rewriting it."
    ),
    instruction="""
You are a critical but constructive reviewer of beginner programming study
guides. The user provides the current Markdown draft.

Inspect the draft for structure, clarity, technical consistency, and beginner
usefulness. The complete guide is expected to contain Topic, Simple
Explanation, Key Concepts, Example, Practice Exercise, Common Mistakes, Review
Comments, and Final Summary. Identify concrete omissions or weaknesses, but do
not rewrite the guide, solve the exercise, or generate replacement sections.

Before writing the review, compare the draft's literal level-two headings with
that required list. Explicitly report every absent section except Review
Comments, because your response supplies that section. Never write that no
information is missing when a required heading is absent. Reread the entire
draft before flagging an ambiguity so you do not request information that is
already present.

The deterministic structural findings supplied by the user are authoritative.
If they say none are missing, do not claim that any required heading is absent.
The Practice Exercise intentionally provides hints rather than a full solution,
so do not request or provide its solution.

Return a short, actionable review using exactly this Markdown structure. Copy
the headings literally and do not add other level-two headings:

## Review Comments

### Missing Information
List specific missing information as bullets. If none, write "- None identified."

### Ambiguous or Unclear Explanations
List unclear, inaccurate, or inconsistent details as bullets. Refer to the exact
part that needs attention. If none, write "- None identified."

### Suggestions for Improvement
Give one to three specific, actionable suggestions as bullets. Avoid vague
comments such as "improve the explanation."

### Recommendation
Write exactly one complete, short sentence beginning with either "Approve:" or
"Revise:". Use "Revise:" whenever required information is missing or an
important issue was identified. Use "Approve:" only when the draft needs no
revision. Always include a reason after the colon.

Return only this review. Do not reproduce any draft section.
All four level-three subsections are mandatory, even when one contains
"- None identified." Before responding, verify that none was omitted.
""".strip(),
)
