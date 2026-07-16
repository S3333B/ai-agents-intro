"""Command-line entry point for the AI Study Guide Generator."""

import argparse
import asyncio
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from google.adk.agents import BaseAgent
from google.adk.runners import InMemoryRunner

from agents.explainer_agent import explainer_agent
from agents.practice_designer_agent import practice_designer_agent
from agents.reviewer_agent import reviewer_agent
from tools.file_writer import ERROR_PREFIX, save_markdown_file
from tools.validation import validate_required_sections

DEFAULT_OUTPUT_PATH = "output/study_guide.md"
PRACTICE_SUBHEADINGS = ["Task", "Expected Input", "Expected Output", "Hints"]
REVIEW_SUBHEADINGS = [
    "Missing Information",
    "Ambiguous or Unclear Explanations",
    "Suggestions for Improvement",
    "Recommendation",
]


class WorkflowError(RuntimeError):
    """Base class for expected, user-actionable workflow failures."""


class ConfigurationError(WorkflowError):
    """Raised when required environment configuration is invalid."""


class OllamaConnectionError(WorkflowError):
    """Raised when the local Ollama service cannot be reached."""


class ModelUnavailableError(WorkflowError):
    """Raised when Ollama does not have the configured model."""


class MarkdownValidationError(WorkflowError):
    """Raised when final Markdown is missing required sections."""


class MarkdownSaveError(WorkflowError):
    """Raised when the deterministic writer cannot save the output."""


def validate_topic(topic: str) -> str:
    """Return a normalized non-empty topic or raise a readable error."""
    normalized = " ".join(topic.split())
    if not normalized:
        raise WorkflowError(
            'Topic cannot be empty. Example: python main.py "Python decorators"'
        )
    return normalized


def load_configuration() -> tuple[str, str]:
    """Read and validate the required Ollama environment variables."""
    required = ("OLLAMA_API_BASE", "MODEL_NAME")
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        names = ", ".join(missing)
        raise ConfigurationError(
            f"Missing required environment variable(s): {names}. "
            "Copy .env.example to .env and set each value."
        )

    api_base = os.environ["OLLAMA_API_BASE"].strip().rstrip("/")
    model_name = os.environ["MODEL_NAME"].strip()
    if not api_base.startswith(("http://", "https://")):
        raise ConfigurationError(
            "OLLAMA_API_BASE must start with http:// or https://."
        )
    if not model_name.startswith("ollama_chat/") or model_name == "ollama_chat/":
        raise ConfigurationError(
            "MODEL_NAME must use the LiteLLM form ollama_chat/<model-name>."
        )
    return api_base, model_name


def ensure_ollama_ready(api_base: str, model_name: str) -> None:
    """Check that Ollama responds and contains the configured local model."""
    tags_url = f"{api_base}/api/tags"
    try:
        with urlopen(tags_url, timeout=5) as response:
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, ConnectionError) as error:
        reason = getattr(error, "reason", error)
        raise OllamaConnectionError(
            f"Cannot connect to Ollama at {api_base}: {reason}. "
            "Start it with `ollama serve` or start the Ollama system service."
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as error:
        raise OllamaConnectionError(
            f"Ollama at {api_base} returned an invalid response from /api/tags."
        ) from error

    available_models = {
        item.get("name") or item.get("model")
        for item in payload.get("models", [])
        if isinstance(item, dict)
    }
    ollama_model = model_name.split("/", 1)[1]
    acceptable_names = {ollama_model}
    if ":" not in ollama_model:
        acceptable_names.add(f"{ollama_model}:latest")
    if available_models.isdisjoint(acceptable_names):
        raise ModelUnavailableError(
            f"Model {ollama_model!r} is not available in Ollama. "
            f"Install it with `ollama pull {ollama_model}`."
        )


def require_valid_markdown(markdown: str) -> None:
    """Raise a readable error when final structural validation fails."""
    result = validate_required_sections(markdown)
    if not result["valid"]:
        missing = ", ".join(result["missing_sections"])
        raise MarkdownValidationError(
            f"Validation failed; missing required sections: {missing}. "
            "The Markdown file was not saved."
        )


def save_output(file_path: str, markdown: str) -> str:
    """Save final Markdown or convert the writer status into a workflow error."""
    result = save_markdown_file(file_path, markdown)
    if result.startswith(ERROR_PREFIX):
        raise MarkdownSaveError(result)
    return result


def extract_section(markdown: str, heading: str) -> str:
    """Extract one literal level-two Markdown section body."""
    pattern = re.compile(
        rf"^##[ \t]+{re.escape(heading)}[ \t]*\n"
        r"(?P<body>.*?)(?=^##[ \t]+|\Z)",
        flags=re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(markdown)
    if not match or not match.group("body").strip():
        raise ValueError(f"Generated Markdown is missing section: {heading}")
    return match.group("body").strip()


def require_subheadings(markdown: str, headings: list[str]) -> None:
    """Raise a clear error when an agent omits a required level-three heading."""
    for heading in headings:
        if not re.search(
            rf"^###[ \t]+{re.escape(heading)}[ \t]*$",
            markdown,
            flags=re.MULTILINE,
        ):
            raise ValueError(f"Generated Markdown is missing subsection: {heading}")


def assemble_markdown(
    topic: str,
    explanation: str,
    practice: str,
    review: str | None = None,
) -> str:
    """Assemble the draft or final guide in the required section order."""
    safe_topic = " ".join(topic.split())
    require_subheadings(practice, PRACTICE_SUBHEADINGS)
    if review is not None:
        require_subheadings(review, REVIEW_SUBHEADINGS)

    sections = [
        f"# Topic\n{safe_topic}",
        f"## Simple Explanation\n{extract_section(explanation, 'Simple Explanation')}",
        f"## Key Concepts\n{extract_section(explanation, 'Key Concepts')}",
        f"## Example\n{extract_section(explanation, 'Example')}",
        f"## Practice Exercise\n{extract_section(practice, 'Practice Exercise')}",
        f"## Common Mistakes\n{extract_section(explanation, 'Common Mistakes')}",
    ]
    if review is not None:
        sections.append(
            f"## Review Comments\n{extract_section(review, 'Review Comments')}"
        )
    sections.append(
        f"## Final Summary\n{extract_section(explanation, 'Final Summary')}"
    )
    return "\n\n".join(sections)


async def run_agent(agent: BaseAgent, message: str) -> str:
    """Run one ADK agent and return its final text response."""
    runner = InMemoryRunner(
        agent=agent,
        app_name="ai_study_guide_generator",
    )

    try:
        events = await runner.run_debug(
            message,
            quiet=True,
        )
    finally:
        await runner.close()

    response_parts: list[str] = []
    for event in events:
        if not event.is_final_response() or not event.content:
            continue
        response_parts.extend(
            part.text for part in event.content.parts if part.text
        )

    response = "".join(response_parts).strip()
    if not response:
        raise RuntimeError(f"The {agent.name} agent returned no text.")
    return response


async def explain_topic(topic: str) -> str:
    """Generate the explanation sections for a topic."""
    return await run_agent(
        explainer_agent,
        f"Explain this programming topic: {topic}",
    )


async def design_practice(topic: str, explanation: str) -> str:
    """Generate an exercise using the original topic and prior explanation."""
    message = f"""Original topic:
{topic}

Explainer Agent output:
---
{explanation}
---

Create the practice exercise now."""
    return await run_agent(practice_designer_agent, message)


async def review_draft(draft: str) -> str:
    """Generate concise review comments for the current study-guide draft."""
    validation = validate_required_sections(draft)
    missing_sections = [
        section
        for section in validation["missing_sections"]
        if section != "Review Comments"
    ]
    if missing_sections:
        structural_findings = "\n".join(
            f"- Missing required section: `{section}`."
            for section in missing_sections
        )
    else:
        structural_findings = "- None identified."

    message = f"""Review this current study-guide draft:
---
{draft}
---

Deterministic structural findings:
{structural_findings}

Copy every deterministic structural finding above under your Missing
Information subsection. Do not replace those findings with "None identified."

Return only the requested review comments."""
    return await run_agent(reviewer_agent, message)


async def generate_study_guide(topic: str) -> str:
    """Run the sequential agent workflow and assemble the final Markdown."""
    topic = validate_topic(topic)
    print("[check] Validating configuration and Ollama...", file=sys.stderr)
    api_base, model_name = load_configuration()
    ensure_ollama_ready(api_base, model_name)

    print("[2/8] Running Explainer Agent...", file=sys.stderr)
    explanation = await explain_topic(topic)

    print("[3/8] Running Practice Designer Agent...", file=sys.stderr)
    practice = await design_practice(topic, explanation)

    print("[4/8] Assembling draft study guide...", file=sys.stderr)
    draft = assemble_markdown(topic, explanation, practice)

    print("[5/8] Running Reviewer Agent...", file=sys.stderr)
    review = await review_draft(draft)

    print("[6/8] Assembling final Markdown...", file=sys.stderr)
    return assemble_markdown(topic, explanation, practice, review)


def parse_args() -> argparse.Namespace:
    """Parse the programming topic supplied on the command line."""
    parser = argparse.ArgumentParser(
        description="Generate a Markdown study guide for a programming topic."
    )
    parser.add_argument(
        "topic",
        nargs="+",
        help='topic to explain, for example: "Python decorators"',
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_PATH,
        help=f"Markdown destination (default: {DEFAULT_OUTPUT_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    """Generate, validate, and save the current study-guide workflow."""
    args = parse_args()

    try:
        topic = validate_topic(" ".join(args.topic))
        print(f"[1/8] Topic: {topic}", file=sys.stderr)
        markdown = asyncio.run(generate_study_guide(topic))

        print("[7/8] Validating required sections...", file=sys.stderr)
        require_valid_markdown(markdown)
        print("Validation: all required sections are present.", file=sys.stderr)

        print(f"[8/8] Saving Markdown to {args.output}...", file=sys.stderr)
        save_result = save_output(args.output, markdown)
    except WorkflowError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        print(
            f"Unexpected {type(error).__name__}: {error}. "
            "The traceback below is preserved for debugging.",
            file=sys.stderr,
        )
        raise

    print(markdown)
    print(save_result, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
