"""Pytest configuration and fixtures for ds-templater tests."""

import pathlib
import tempfile
from collections.abc import Generator, Mapping
from typing import Any

import pytest

from ds_templater.config import (
    ConfirmQuestion,
    ListQuestion,
    MultiSelectQuestion,
    SimpleTypes,
    TemplateConfig,
    TextQuestion,
)


@pytest.fixture
def temp_dir() -> Generator[pathlib.Path]:
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield pathlib.Path(tmp_dir)


@pytest.fixture
def sample_template_config() -> TemplateConfig:
    """Create a sample template configuration for testing."""

    class SampleTemplateConfig(TemplateConfig):
        name = "Sample Template"
        description = "A sample template for testing"
        template_group = "test"
        location = "sample-template"
        slug = "sample-template"
        welcome_message = "Welcome to the sample template!"

        questions = [
            TextQuestion("project_name", "What's your project name?", default="test-project"),
            ListQuestion("framework", "Choose framework:", ["pandas", "numpy"], default="pandas"),
            ConfirmQuestion("use_docker", "Use Docker?", default=True),
            MultiSelectQuestion("features", "Select features:", ["api", "dashboard"], default=["api"]),
        ]

        def build_context(self, context: Mapping[str, SimpleTypes]) -> dict[str, SimpleTypes]:
            """Add custom context for testing."""
            result = dict(context)
            project_name = context.get("project_name")
            if isinstance(project_name, str):
                result["project_slug"] = project_name.lower().replace(" ", "-")
            return result

        def should_include_file(self, file_path: pathlib.Path, context: Mapping[str, SimpleTypes]) -> bool:
            """Custom file inclusion logic for testing."""
            if "exclude" in str(file_path):
                return False
            return True

        def get_conditional_directories(self) -> dict[str, tuple[str, Any]]:
            """Define conditional directories for testing."""
            return {"api": ("include_api", True), "docker": ("use_docker", True)}

    return SampleTemplateConfig()


@pytest.fixture
def sample_context() -> dict[str, Any]:
    """Create a sample context for testing."""
    return {
        "project_name": "test-project",
        "framework": "pandas",
        "use_docker": True,
        "features": ["api", "dashboard"],
        "include_api": True,
    }


@pytest.fixture
def mock_console():
    """Mock console for testing."""
    from unittest.mock import Mock

    console = Mock()
    console.print = Mock()
    return console
