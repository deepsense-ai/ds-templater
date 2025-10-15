"""Tests for ds_templater.renderer module."""

import pathlib
from typing import Any
from unittest.mock import patch

import yaml

from ds_templater import TemplateConfig
from ds_templater.config import SimpleTypes
from ds_templater.renderer import TemplateRenderer, slugify


class TestSlugify:
    """Test slugify function."""

    def test_slugify_basic(self):
        """Test basic slugify functionality."""
        assert slugify("hello-world") == "hello_world"
        assert slugify("test-string") == "test_string"
        assert slugify("no-hyphens") == "no_hyphens"

    def test_slugify_no_hyphens(self):
        """Test slugify with strings that have no hyphens."""
        assert slugify("hello") == "hello"
        assert slugify("test") == "test"
        assert slugify("") == ""


class TestTemplateRenderer:
    """Test TemplateRenderer class."""

    def test_renderer_creation(self):
        """Test creating a TemplateRenderer."""
        renderer = TemplateRenderer()

        assert renderer.console is not None

    def test_prompt_template_questions_no_cli_args(self, sample_template_config: TemplateConfig):
        """Test prompting for questions without CLI args."""
        renderer = TemplateRenderer()

        with patch("ds_templater.config.questionary") as mock_questionary:
            # Mock the questionary responses
            mock_questionary.text.return_value.ask.return_value = "test-project"
            mock_questionary.select.return_value.ask.return_value = "pandas"
            mock_questionary.confirm.return_value.ask.return_value = True
            mock_questionary.checkbox.return_value.ask.return_value = ["api"]

            answers = renderer.prompt_template_questions(sample_template_config)

            assert answers["project_name"] == "test-project"
            assert answers["framework"] == "pandas"
            assert answers["use_docker"] is True
            assert answers["features"] == ["api"]

    def test_prompt_template_questions_with_cli_args(self, sample_template_config: TemplateConfig):
        """Test prompting for questions with CLI args."""
        renderer = TemplateRenderer()
        cli_args = {"project_name": "cli-project", "framework": "numpy"}

        with patch("ds_templater.config.questionary") as mock_questionary:
            # Mock the questionary responses for non-CLI questions
            mock_questionary.confirm.return_value.ask.return_value = False
            mock_questionary.checkbox.return_value.ask.return_value = ["dashboard"]

            answers = renderer.prompt_template_questions(sample_template_config, cli_args)

            # CLI args should be used
            assert answers["project_name"] == "cli-project"
            assert answers["framework"] == "numpy"

            # Other questions should be prompted
            assert answers["use_docker"] is False
            assert answers["features"] == ["dashboard"]

    def test_create_project_basic(self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path):
        """Test basic project creation."""
        # Create template directory with files
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create a simple template file
        template_file = template_dir / "README.md.j2"
        template_file.write_text("# {{ project_name }}\n\nA project using {{ framework }}.")

        # Create a static file
        static_file = template_dir / "requirements.txt"
        static_file.write_text("pandas>=1.0.0\nnumpy>=1.0.0")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        context: dict[str, SimpleTypes] = {
            "project_name": "Test Project",
            "framework": "pandas",
            "use_docker": True,
            "features": ["api"],
        }

        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree") as mock_display:
            renderer.create_project(sample_template_config, template_dir, str(project_path), context)

            # Check that project directory was created
            assert project_path.exists()

            # Check that template file was rendered
            readme_file = project_path / "README.md"
            assert readme_file.exists()
            readme_content = readme_file.read_text()
            assert "Test Project" in readme_content
            assert "pandas" in readme_content

            # Check that static file was copied
            requirements_file = project_path / "requirements.txt"
            assert requirements_file.exists()
            requirements_content = requirements_file.read_text()
            assert "pandas>=1.0.0" in requirements_content

            # Check that template config file was skipped
            config_file_output = project_path / "template_config.py"
            assert not config_file_output.exists()

            # Check that display was called
            mock_display.assert_called_once_with(str(project_path))

    def test_create_project_with_conditional_directories(
        self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path
    ):
        """Test project creation with conditional directories."""
        # Create template directory structure
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create conditional directories
        api_dir = template_dir / "api"
        api_dir.mkdir()
        api_file = api_dir / "main.py.j2"
        api_file.write_text("# API for {{ project_name }}")

        docker_dir = template_dir / "docker"
        docker_dir.mkdir()
        docker_file = docker_dir / "Dockerfile.j2"
        docker_file.write_text("FROM python:3.9")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        context: dict[str, SimpleTypes] = {
            "project_name": "Test Project",
            "framework": "pandas",
            "use_docker": True,
            "include_api": True,
            "features": ["api"],
        }

        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(sample_template_config, template_dir, str(project_path), context)

            # Check that API directory was included
            api_output_dir = project_path / "api"
            assert api_output_dir.exists()
            api_output_file = api_output_dir / "main.py"
            assert api_output_file.exists()
            api_content = api_output_file.read_text()
            assert "API for Test Project" in api_content

            # Check that Docker directory was included
            docker_output_dir = project_path / "docker"
            assert docker_output_dir.exists()
            docker_output_file = docker_output_dir / "Dockerfile"
            assert docker_output_file.exists()
            docker_content = docker_output_file.read_text()
            assert "FROM python:3.9" in docker_content

    def test_create_project_with_file_exclusion(self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path):
        """Test project creation with file exclusion logic."""
        # Create template directory structure
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create files that should be excluded
        exclude_file = template_dir / "exclude_this.py"
        exclude_file.write_text("This should be excluded")

        # Create files that should be included
        include_file = template_dir / "include_this.py"
        include_file.write_text("This should be included")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        context: dict[str, SimpleTypes] = {
            "project_name": "Test Project",
            "framework": "pandas",
            "use_docker": True,
            "features": ["api"],
        }

        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(sample_template_config, template_dir, str(project_path), context)

            # Check that excluded file is not present
            exclude_output_file = project_path / "exclude_this.py"
            assert not exclude_output_file.exists()

            # Check that included file is present
            include_output_file = project_path / "include_this.py"
            assert include_output_file.exists()
            include_content = include_output_file.read_text()
            assert "This should be included" in include_content

    def test_create_project_with_dynamic_directory_names(
        self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path, sample_context: dict[str, Any]
    ):
        """Test project creation with dynamic directory names using Jinja2."""
        # Create template directory structure
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create directory with Jinja2 template name
        dynamic_dir = template_dir / "{{ project_name | slugify }}_project"
        dynamic_dir.mkdir()
        dynamic_file = dynamic_dir / "config.py.j2"
        dynamic_file.write_text("# Config for {{ project_name }}")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(sample_template_config, template_dir, str(project_path), sample_context)

            # Check that dynamic directory was created with rendered name
            expected_dir_name = "test_project_project"  # slugified project name + _project
            dynamic_output_dir = project_path / expected_dir_name
            assert dynamic_output_dir.exists()

            # Check that file in dynamic directory was rendered
            dynamic_output_file = dynamic_output_dir / "config.py"
            assert dynamic_output_file.exists()
            dynamic_content = dynamic_output_file.read_text()
            assert "Config for test-project" in dynamic_content

    def test_create_project_docker_compose_merging(
        self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path, sample_context: dict[str, Any]
    ):
        """Test Docker Compose file merging."""
        # Create template directory structure
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create existing docker-compose file
        existing_compose = template_dir / "docker-compose.yml"
        existing_compose.write_text("""
version: '3.8'
services:
  app:
    image: python:3.9
    ports:
      - "8000:8000"
""")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(sample_template_config, template_dir, str(project_path), sample_context)

            # Check that docker-compose file exists
            compose_file = project_path / "docker-compose.yml"
            assert compose_file.exists()

            # The file should be copied as-is since it's not a .j2 file
            compose_content = compose_file.read_text()
            assert "version: '3.8'" in compose_content

    def test_create_project_welcome_message(self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path):
        """Test project creation with welcome message."""
        # Create template directory structure
        template_dir = temp_dir / "template"
        template_dir.mkdir()

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        project_path = temp_dir / "output"
        context: dict[str, SimpleTypes] = {
            "project_name": "Test Project",
            "framework": "pandas",
            "use_docker": True,
            "features": ["api"],
        }

        renderer = TemplateRenderer()

        with patch.object(renderer, "_display_project_tree"), patch.object(renderer.console, "print") as mock_print:
            renderer.create_project(sample_template_config, template_dir, str(project_path), context)

            # Check that welcome message was printed
            welcome_calls = [
                call for call in mock_print.call_args_list if "Welcome to the sample template!" in str(call)
            ]
            assert len(welcome_calls) > 0

    def test_merge_docker_compose_files(self):
        """Test Docker Compose file merging logic."""
        renderer = TemplateRenderer()

        existing_content = """
version: '3.8'
services:
  app:
    image: python:3.9
    ports:
      - "8000:8000"
"""

        new_content = """
version: '3.8'
services:
  app:
    environment:
      - DEBUG=true
  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=testdb
"""

        result = renderer._merge_docker_compose_files(existing_content, new_content)

        # Parse the result to verify merging
        parsed = yaml.safe_load(result)

        # Should have both services
        assert "app" in parsed["services"]
        assert "db" in parsed["services"]

        # App service should have both ports and environment
        app_service = parsed["services"]["app"]
        assert "ports" in app_service
        assert "environment" in app_service
        assert app_service["environment"] == ["DEBUG=true"]

    def test_deep_merge_dicts(self):
        """Test deep dictionary merging."""
        renderer = TemplateRenderer()

        dict1 = {"a": 1, "b": {"c": 2, "d": [1, 2]}, "e": [1, 2, 3]}

        dict2 = {"b": {"c": 3, "f": 4}, "e": [4, 5], "g": 5}

        result = renderer._deep_merge_dicts(dict1, dict2)

        # Check merged values
        assert result["a"] == 1  # From dict1
        assert result["g"] == 5  # From dict2
        assert result["b"]["c"] == 3  # From dict2 (overwrites dict1)
        assert result["b"]["d"] == [1, 2]  # From dict1 (preserved)
        assert result["b"]["f"] == 4  # From dict2
        assert result["e"] == [1, 2, 3, 4, 5]  # Merged lists

    def test_display_project_tree(self, temp_dir: pathlib.Path):
        """Test project tree display."""
        # Create a sample project structure
        project_path = temp_dir / "test-project"
        project_path.mkdir()

        # Create some files and directories
        (project_path / "src").mkdir()
        (project_path / "src" / "main.py").write_text("print('hello')")
        (project_path / "README.md").write_text("# Test Project")
        (project_path / ".git").mkdir()  # Should be skipped
        (project_path / "__pycache__").mkdir()  # Should be skipped

        renderer = TemplateRenderer()

        with patch.object(renderer.console, "print") as mock_print:
            renderer._display_project_tree(str(project_path))

            # Should have called console.print
            assert mock_print.called

    def test_create_project_overwrite_existing(self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path):
        """Test project creation when target directory already exists."""
        # Create existing project directory
        project_path = temp_dir / "existing-project"
        project_path.mkdir()
        (project_path / "existing-file.txt").write_text("existing content")

        # Create template directory
        template_dir = temp_dir / "template"
        template_dir.mkdir()
        template_file = template_dir / "README.md.j2"
        template_file.write_text("# {{ project_name }}")

        # Create template config file
        config_file = template_dir / "template_config.py"
        config_file.write_text("# Template config")

        context: dict[str, SimpleTypes] = {
            "project_name": "Test Project",
            "framework": "pandas",
            "use_docker": True,
            "features": ["api"],
        }

        renderer = TemplateRenderer()

        # Mock questionary.confirm to return True (overwrite)
        with (
            patch("ds_templater.config.questionary.confirm") as mock_confirm,
            patch.object(renderer, "_display_project_tree"),
        ):
            mock_confirm.return_value.ask.return_value = True

            renderer.create_project(sample_template_config, template_dir, str(project_path), context)

            # Check that new content was created
            readme_file = project_path / "README.md"
            assert readme_file.exists()
            readme_content = readme_file.read_text()
            assert "Test Project" in readme_content
