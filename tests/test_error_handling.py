"""Tests for user-actionable workflow errors."""

import io
import os
import unittest
from unittest.mock import patch
from urllib.error import URLError

from main import (
    ConfigurationError,
    MarkdownSaveError,
    MarkdownValidationError,
    ModelUnavailableError,
    OllamaConnectionError,
    WorkflowError,
    ensure_ollama_ready,
    load_configuration,
    require_valid_markdown,
    save_output,
    validate_topic,
)


class ErrorHandlingTests(unittest.TestCase):
    """Check that expected failures provide specific, readable feedback."""

    def test_empty_topic_is_rejected(self) -> None:
        with self.assertRaisesRegex(WorkflowError, "Topic cannot be empty"):
            validate_topic("   \t\n")

    def test_missing_environment_variables_are_listed(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(
                ConfigurationError,
                "OLLAMA_API_BASE, MODEL_NAME",
            ):
                load_configuration()

    def test_invalid_model_provider_is_rejected(self) -> None:
        environment = {
            "OLLAMA_API_BASE": "http://localhost:11434",
            "MODEL_NAME": "qwen2.5:3b",
        }
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ConfigurationError, "ollama_chat/"):
                load_configuration()

    def test_unreachable_ollama_has_startup_advice(self) -> None:
        with patch("main.urlopen", side_effect=URLError("connection refused")):
            with self.assertRaisesRegex(OllamaConnectionError, "ollama serve"):
                ensure_ollama_ready(
                    "http://localhost:11434",
                    "ollama_chat/qwen2.5:3b",
                )

    def test_missing_model_has_pull_advice(self) -> None:
        response = io.StringIO('{"models": [{"name": "other:latest"}]}')
        with patch("main.urlopen", return_value=response):
            with self.assertRaisesRegex(
                ModelUnavailableError,
                "ollama pull qwen2.5:3b",
            ):
                ensure_ollama_ready(
                    "http://localhost:11434",
                    "ollama_chat/qwen2.5:3b",
                )

    def test_validation_failure_lists_missing_sections(self) -> None:
        with self.assertRaisesRegex(
            MarkdownValidationError,
            "Simple Explanation.*Final Summary",
        ):
            require_valid_markdown("# Topic\nPython")

    def test_file_write_failure_is_reported(self) -> None:
        with self.assertRaisesRegex(MarkdownSaveError, "Error saving"):
            save_output("/tmp", "# Markdown")


if __name__ == "__main__":
    unittest.main()
