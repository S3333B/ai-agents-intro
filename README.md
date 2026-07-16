# AI Agents in Python

## Description

This project is a local AI Study Guide Generator built with Python, Google ADK,
LiteLLM, and Ollama. It receives a programming topic and runs three focused
agents in sequence:

```text
Topic input
    ↓
Explainer Agent
    ↓
Practice Designer Agent
    ↓
Draft Study Guide
    ↓
Reviewer Agent
    ↓
Final Markdown Assembly
    ↓
Validation Tool
    ↓
Save Markdown Tool
```

The result is a structured study guide containing a simple explanation, key
concepts, an example, a short exercise, common mistakes, review comments, and a
final summary. Model-generated content is assembled, checked, and saved using
deterministic Python code.

## Requirements

- Python 3.10 or newer. The project was tested with Python 3.10.12.
- Ollama. The tested client version was 0.16.1.
- The `qwen2.5:3b` Ollama model, approximately 1.9 GB.
- About 2 GB of free storage for the model, plus space for the Python virtual
  environment.
- Enough memory to run the selected local model. More memory may be required if
  `MODEL_NAME` is changed to a larger model.
- Python packages from `requirements.txt`:
  - `google-adk==2.4.0`
  - `litellm==1.92.0`
  - `python-dotenv==1.2.2`

The completed workflow was tested on an AMD Ryzen AI 9 HX 370 system with 12
cores, 24 threads, and 11 GiB of total system RAM. No NVIDIA GPU was
detected in the test environment. Hardware with fewer CPU cores or less memory
may respond more slowly.

## Setup

Install Ollama using the instructions for your operating system in the
[official Ollama documentation](https://docs.ollama.com/). Then open a terminal
in the project directory and create the Python environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Pull the configured local model:

```bash
ollama pull qwen2.5:3b
```

If Ollama is not already running as a service, start it in a separate terminal:

```bash
ollama serve
```

Confirm that the model responds before testing the agents:

```bash
ollama run qwen2.5:3b "Reply with exactly: LOCAL_MODEL_OK"
```

The expected response is `LOCAL_MODEL_OK`.

## Configuration

The application loads configuration from `.env`. The committed `.env.example`
contains the required variable names and safe local defaults:

```dotenv
OLLAMA_API_BASE=http://localhost:11434
MODEL_NAME=ollama_chat/qwen2.5:3b
```

`MODEL_NAME` uses the LiteLLM provider prefix `ollama_chat/`. Ollama commands,
such as `ollama pull`, use only the underlying name `qwen2.5:3b`.

The real `.env` file is ignored by Git. Do not add API keys, tokens, or other
secrets to `.env.example`. This local configuration does not require an API key.

Before starting the agents, the program checks that:

- the topic is not empty;
- both environment variables exist;
- `MODEL_NAME` starts with `ollama_chat/`;
- Ollama responds at `OLLAMA_API_BASE`;
- the selected model is installed locally.

LiteLLM and ADK configuration references are available in the
[LiteLLM Ollama provider guide](https://docs.litellm.ai/docs/providers/ollama)
and [ADK Ollama documentation](https://adk.dev/agents/models/ollama/).

### Troubleshooting

- `Topic cannot be empty`: provide a topic such as `"Python decorators"`.
- `Missing required environment variable(s)`: recreate `.env` from
  `.env.example` and check both values.
- `MODEL_NAME must use the LiteLLM form`: use
  `ollama_chat/qwen2.5:3b`, not only `qwen2.5:3b`.
- `Cannot connect to Ollama`: start Ollama and confirm it responds with
  `ollama list`.
- `Model ... is not available`: run `ollama pull <model-name>` using the name
  after `ollama_chat/`.
- `Validation failed`: inspect the listed missing headings. Invalid Markdown is
  not saved.
- `Error saving Markdown file`: verify that the destination parent is writable
  and that the destination is not an existing directory.
- Unexpected errors preserve their exception type and traceback for debugging.

## How to Run

Activate the virtual environment and run the workflow with a topic:

```bash
source .venv/bin/activate
python main.py "Python decorators"
```

The program prints progress for all workflow steps, prints the final Markdown,
validates it, and saves it to `output/study_guide.md`.

Choose another output path with `--output`:

```bash
python main.py "HTTP status codes" --output output/http_status_codes.md
```

Display CLI help:

```bash
python main.py --help
```

Run the automated error-handling tests without generating model responses:

```bash
python -m unittest discover -v
```

The test suite currently contains seven tests and completes with `OK`.

## Example Input

```text
Python list comprehensions
```

Equivalent command:

```bash
python main.py "Python list comprehensions"
```

Other tested topics include `Python decorators` and `HTTP status codes`.

## Example Output

The generated text varies, but its final structure is deterministic. A shortened
example looks like this:

````markdown
# Topic
Python list comprehensions

## Simple Explanation
List comprehensions provide a concise way to create lists from iterables.

## Key Concepts
- They combine an expression with iteration.
- An optional condition can filter values.

## Example
```python
squares = [number**2 for number in range(5)]
```

## Practice Exercise
Create a list containing only the even values from a small list.

## Common Mistakes
- Do not add a colon; list comprehensions use bracket syntax.

## Review Comments
Revise any unclear or incomplete parts identified in the draft.

## Final Summary
Use list comprehensions for small, readable list transformations.
````

After a successful run, the terminal also reports:

```text
Validation: all required sections are present.
Markdown saved to: .../output/study_guide.md
```

## Project Structure

```text
ai-agents-intro/
├── agents/
│   ├── __init__.py
│   ├── explainer_agent.py
│   ├── practice_designer_agent.py
│   └── reviewer_agent.py
├── tools/
│   ├── __init__.py
│   ├── file_writer.py
│   └── validation.py
├── data/
│   └── topic_examples.json
├── output/
│   └── study_guide.md
├── tests/
│   ├── __init__.py
│   └── test_error_handling.py
├── .env.example
├── .gitignore
├── main.py
├── README.md
└── requirements.txt
```

`main.py` contains the readable sequential workflow and deterministic Markdown
assembly. Generated files are written under `output/` by default.

## Agents

### Explainer Agent

The Explainer Agent receives the original programming topic. It generates the
simple explanation, key concepts, a self-contained example, common beginner
mistakes, and a short summary. It does not create the exercise or review its own
work.

### Practice Designer Agent

The Practice Designer Agent receives both the original topic and the Explainer
Agent's output. It creates one small beginner exercise intended to take 10 to 20
minutes, with expected input, expected output, and one or two hints. It does not
repeat the full explanation or provide the complete solution.

### Reviewer Agent

The Reviewer Agent receives the assembled draft plus deterministic information
about missing sections. It comments on missing information, ambiguous details,
and possible improvements, then gives an `Approve:` or `Revise:` recommendation.
It does not rewrite the guide, apply its suggestions, or save files.

All three agents use Google ADK with
`LiteLlm(model="ollama_chat/qwen2.5:3b")`.

## Tools

### Markdown File Writer

`save_markdown_file()` in `tools/file_writer.py` creates parent directories,
writes UTF-8 Markdown, and returns either the saved path or a readable error.
It is independent from ADK and does not use a language model.

### Required-Section Validator

`validate_required_sections()` in `tools/validation.py` checks for the exact
Markdown headings `Topic`, `Simple Explanation`, `Key Concepts`, `Example`,
`Practice Exercise`, `Common Mistakes`, `Review Comments`, and `Final Summary`.
It returns a validity flag and the ordered list of missing sections.

The workflow also checks required exercise and reviewer subsections before final
assembly. Validation is structural only; it does not prove that generated facts
or code are correct.

## Self-Validation Checklist

- [x] The required project directories and files exist.
- [x] A local Python virtual environment was created.
- [x] Google ADK, LiteLLM, and python-dotenv are pinned in `requirements.txt`.
- [x] Ollama responds locally with `qwen2.5:3b`.
- [x] `.env.example` documents every required configuration variable.
- [x] `.env`, virtual environments, caches, and secrets are ignored by Git.
- [x] Three agents have separate, documented responsibilities.
- [x] The Practice Designer receives the topic and Explainer output.
- [x] The Reviewer receives the assembled draft.
- [x] The workflow follows the required sequential order.
- [x] The final Markdown contains all eight required sections in the correct
  order.
- [x] `save_markdown_file()` was tested independently and through the workflow.
- [x] `validate_required_sections()` was tested with complete and incomplete
  Markdown.
- [x] Empty input, missing configuration, unavailable Ollama, missing models,
  validation failures, and file errors produce readable feedback.
- [x] The default output is saved to `output/study_guide.md`.
- [x] The workflow was exercised with multiple programming topics.
- [x] Seven automated error-handling tests pass with `python -m unittest
  discover -v`.
- [x] No real API key, token, or secret is committed.

## Reflection

### What is the difference between a direct LLM call and an AI agent?

A direct LLM call sends messages to a model and returns generated text. It does
not inherently define a stable responsibility, manage workflow state, call
deterministic tools, or pass results to another specialist. An AI agent combines
a model with a role, explicit instructions, execution logic, and optionally
tools. In this project, the agents still use LLM calls internally, but ADK and
the surrounding Python workflow determine what each call is responsible for and
how its result affects later steps.

### What role does each agent have in the system?

The Explainer Agent teaches the topic and supplies the core educational content.
The Practice Designer Agent turns that content into a small concrete exercise.
The Reviewer Agent inspects the assembled draft and produces short quality
comments rather than replacing it. This separation reduces repetition and makes
each prompt easier to understand and test.

### What role does each tool have in the system?

The file writer makes output persistence predictable: the same path and content
produce the same UTF-8 file operation or a clear error. The validator checks the
required Markdown contract and reports exactly which headings are missing. These
tasks are deterministic and therefore should not be delegated to a language
model.

### What was the most difficult part of the project?

The most difficult part was preserving a strict structure while using a small,
nondeterministic model. The model sometimes renamed or omitted headings even
when the prompt listed them exactly. It also occasionally produced a Reviewer
comment that contradicted a section already present. The solution was to keep
generation focused, assemble all final sections in one Python function, inject
deterministic validation findings into the Reviewer context, and reject missing
sections or subsections before saving.

### What limitation was observed with the selected model?

`qwen2.5:3b` is small enough to run locally on the tested machine, but it does
not follow formatting and factual constraints perfectly. During testing it
occasionally omitted a required heading, proposed inconsistent input/output, or
made an incorrect syntax claim. Prompt improvements reduced these issues but did
not eliminate them. The model also adds noticeable latency because the workflow
runs three sequential inferences; a complete run can take around a minute or
longer on the tested environment.

## Known Limitations

- Output is nondeterministic. Repeating the same topic can produce different
  wording, examples, exercises, and reviewer recommendations.
- Structural validation cannot detect hallucinations, misleading explanations,
  unsafe examples, or code that looks plausible but is incorrect.
- The Reviewer is also model-generated. Its comments may overlook a problem or
  incorrectly criticize content that is already present. Suggestions are not
  applied automatically.
- The small `qwen2.5:3b` model trades quality and instruction-following ability
  for lower local resource requirements.
- The three model calls run sequentially, so total latency is higher than a
  single direct LLM request. The first request can be slower while Ollama loads
  the model into memory.
- Strict heading checks can reject otherwise useful content when the model
  changes a required title or omits a required subsection.
- The application requires a reachable Ollama instance and a locally installed
  model. It does not automatically download or start either one.
- The default path is overwritten on each successful run. Use `--output` to
  preserve multiple guides.
- Prompts and examples are written in English, so consistent output in other
  languages is not guaranteed.
