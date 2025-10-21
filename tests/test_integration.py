"""Integration tests for ds_templater package."""

import pathlib
from typing import Any
from unittest.mock import patch

from rich.console import Console

from ds_templater.cli import CLICommands
from ds_templater.config import SimpleTypes
from ds_templater.hooks import HookConfig
from ds_templater.registry import TemplateRegistry
from ds_templater.renderer import TemplateRenderer


class TestEndToEndIntegration:
    """Test end-to-end integration scenarios."""

    def test_full_template_creation_workflow(self, temp_dir: pathlib.Path):
        """Test complete template creation workflow."""
        # Create template directory structure
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        template_dir = templates_dir / "test-template"
        template_dir.mkdir()

        # Create template files
        readme_file = template_dir / "README.md.j2"
        readme_file.write_text("# {{ project_name }}\n\nA project using {{ framework }}.")

        requirements_file = template_dir / "requirements.txt.j2"
        requirements_file.write_text("{{ framework }}>=1.0.0\npandas>=1.0.0")

        # Create template config
        config_file = template_dir / "template_config.py"
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion, ListQuestion, ConfirmQuestion

class TestTemplateConfig(TemplateConfig):
    name = "Test Template"
    description = "A test template for integration testing"
    template_group = "test"
    location = "test-template"
    slug = "test-template"
    welcome_message = "Welcome to your test project!"

    questions = [
        TextQuestion("project_name", "What's your project name?", default="my-project"),
        ListQuestion("framework", "Choose framework:", ["pandas", "numpy"], default="pandas"),
        ConfirmQuestion("use_docker", "Use Docker?", default=True)
    ]

    def build_context(self, context):
        context["project_slug"] = context["project_name"].lower().replace(" ", "-")
        return context

config = TestTemplateConfig()
"""
        config_file.write_text(config_content)

        # Test registry discovery
        registry = TemplateRegistry(templates_dir)
        registry.discover_templates()

        templates = registry.get_templates()
        assert len(templates) == 1

        template_config = templates[0]
        assert template_config.name == "Test Template"
        assert template_config.template_group == "test"

        # Test template rendering
        renderer = TemplateRenderer()

        # Mock questionary responses
        with patch("ds_templater.config.questionary") as mock_questionary:
            mock_questionary.text.return_value.ask.return_value = "Integration Test Project"
            mock_questionary.select.return_value.ask.return_value = "numpy"
            mock_questionary.confirm.return_value.ask.return_value = False

            # Create project
            project_path = temp_dir / "output" / "integration-test-project"
            context: dict[str, SimpleTypes] = {
                "project_name": "Integration Test Project",
                "framework": "numpy",
                "use_docker": False,
            }

            renderer.create_project(template_config, template_dir, str(project_path), context)

            # Verify project was created
            assert project_path.exists()

            # Verify README was rendered
            readme_output = project_path / "README.md"
            assert readme_output.exists()
            readme_content = readme_output.read_text()
            assert "Integration Test Project" in readme_content
            assert "numpy" in readme_content

            # Verify requirements.txt was rendered
            requirements_output = project_path / "requirements.txt"
            assert requirements_output.exists()
            requirements_content = requirements_output.read_text()
            assert "numpy>=1.0.0" in requirements_content
            assert "pandas>=1.0.0" in requirements_content

    def test_cli_commands_integration(self, temp_dir: pathlib.Path):
        """Test CLI commands integration."""
        # Create template directory structure
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        template_dir = templates_dir / "cli-template"
        template_dir.mkdir()

        # Create template files
        readme_file = template_dir / "README.md.j2"
        readme_file.write_text("# {{ project_name }}\n\nCreated via CLI.")

        # Create template config
        config_file = template_dir / "template_config.py"
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion

class CLITemplateConfig(TemplateConfig):
    name = "CLI Template"
    description = "A template for CLI testing"
    template_group = "cli"
    location = "cli-template"
    slug = "cli-template"
    questions = [TextQuestion("project_name", "Project name?", default="cli-project")]

config = CLITemplateConfig()
"""
        config_file.write_text(config_content)

        # Test CLI commands
        cli = CLICommands(templates_dir)

        # Test listing templates
        with patch("ds_templater.cli.console.print") as mock_print:
            cli.list_templates()
            assert mock_print.called

        # Test template selection
        template_config = cli.selector.select_template_interactively(cli.registry, "cli-template")
        assert template_config is not None
        assert template_config.name == "CLI Template"

        # Test parameter handling
        defaults = cli.param_handler.get_template_defaults(template_config)
        assert defaults["project_name"] == "cli-project"

    def test_hooks_integration(self, temp_dir: pathlib.Path):
        """Test hooks integration with template creation."""
        # Create template directory structure
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        template_dir = templates_dir / "hooks-template"
        template_dir.mkdir()

        # Create template files
        readme_file = template_dir / "README.md.j2"
        readme_file.write_text("# {{ project_name }}")

        # Create template config
        config_file = template_dir / "template_config.py"
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion

class HooksTemplateConfig(TemplateConfig):
    name = "Hooks Template"
    description = "A template for hooks testing"
    template_group = "hooks"
    location = "hooks-template"
    slug = "hooks-template"
    questions = [TextQuestion("project_name", "Project name?", default="hooks-project")]

config = HooksTemplateConfig()
"""
        config_file.write_text(config_content)

        # Create hook
        hook_called = False

        def test_hook(path: pathlib.Path, ctx: dict[str, Any], console: Console) -> None:
            nonlocal hook_called
            hook_called = True
            console.print(f"Hook executed for {ctx['project_name']}")

        hook_config = HookConfig(hook=test_hook, name="test-hook", template_groups=["hooks"])

        # Test CLI with hooks
        cli = CLICommands(templates_dir, post_creation_hooks=[hook_config])

        # Mock questionary responses
        with patch("ds_templater.config.questionary") as mock_questionary, patch("ds_templater.cli.console.print"):
            mock_questionary.text.return_value.ask.return_value = "Hooks Test Project"

            # Create project
            project_path = temp_dir / "output" / "hooks-test-project"
            context: dict[str, SimpleTypes] = {"project_name": "Hooks Test Project"}
            template_config = cli.registry.get_templates()[0]

            cli.renderer.create_project(template_config, template_dir, str(project_path), context)

            # Run hooks
            cli._run_post_creation_hooks(project_path, context, template_config)

            # Verify hook was called
            assert hook_called is True

    def test_conditional_directories_integration(self, temp_dir: pathlib.Path):
        """Test conditional directories' integration."""
        # Create template directory structure
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        template_dir = templates_dir / "conditional-template"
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

        # Create template config
        config_file = template_dir / "template_config.py"
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion, ConfirmQuestion

class ConditionalTemplateConfig(TemplateConfig):
    name = "Conditional Template"
    description = "A template with conditional directories"
    template_group = "conditional"
    location = "conditional-template"
    slug = "conditional-template"

    questions = [
        TextQuestion("project_name", "Project name?", default="conditional-project"),
        ConfirmQuestion("include_api", "Include API?", default=True),
        ConfirmQuestion("use_docker", "Use Docker?", default=False)
    ]

    def get_conditional_directories(self):
        return {
            "api": ("include_api", True),
            "docker": ("use_docker", True)
        }

config = ConditionalTemplateConfig()
"""
        config_file.write_text(config_content)

        # Test registry and rendering
        registry = TemplateRegistry(templates_dir)
        registry.discover_templates()

        template_config = registry.get_templates()[0]
        renderer = TemplateRenderer()

        # Test with API included, Docker excluded
        context: dict[str, SimpleTypes] = {
            "project_name": "Conditional Test Project",
            "include_api": True,
            "use_docker": False,
        }

        project_path = temp_dir / "output" / "conditional-test-project"

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(template_config, template_dir, str(project_path), context)

            # Verify API directory was included
            api_output_dir = project_path / "api"
            assert api_output_dir.exists()
            api_output_file = api_output_dir / "main.py"
            assert api_output_file.exists()

            # Verify Docker directory was excluded
            docker_output_dir = project_path / "docker"
            assert not docker_output_dir.exists()

    def test_file_exclusion_integration(self, temp_dir: pathlib.Path):
        """Test file exclusion integration."""
        # Create template directory structure
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        template_dir = templates_dir / "exclusion-template"
        template_dir.mkdir()

        # Create files that should be excluded
        exclude_file = template_dir / "exclude_this.py"
        exclude_file.write_text("This should be excluded")

        # Create files that should be included
        include_file = template_dir / "include_this.py"
        include_file.write_text("This should be included")

        # Create template config
        config_file = template_dir / "template_config.py"
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion

class ExclusionTemplateConfig(TemplateConfig):
    name = "Exclusion Template"
    description = "A template with file exclusion"
    template_group = "exclusion"
    location = "exclusion-template"
    slug = "exclusion-template"
    questions = [TextQuestion("project_name", "Project name?", default="exclusion-project")]

    def should_include_file(self, file_path, context):
        return "exclude" not in str(file_path)

config = ExclusionTemplateConfig()
"""
        config_file.write_text(config_content)

        # Test registry and rendering
        registry = TemplateRegistry(templates_dir)
        registry.discover_templates()

        template_config = registry.get_templates()[0]
        renderer = TemplateRenderer()

        context: dict[str, SimpleTypes] = {"project_name": "Exclusion Test Project"}
        project_path = temp_dir / "output" / "exclusion-test-project"

        with patch.object(renderer, "_display_project_tree"):
            renderer.create_project(template_config, template_dir, str(project_path), context)

            # Verify excluded file is not present
            exclude_output_file = project_path / "exclude_this.py"
            assert not exclude_output_file.exists()

            # Verify included file is present
            include_output_file = project_path / "include_this.py"
            assert include_output_file.exists()
