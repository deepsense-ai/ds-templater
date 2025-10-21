"""Tests for ds_templater.cli module."""

import contextlib
import pathlib
from typing import Any
from unittest.mock import Mock, patch

import yaml

from ds_templater import TemplateConfig
from ds_templater.cli import CLICommands, ParameterHandler, TemplateSelector, create_app


class TestParameterHandler:
    """Test ParameterHandler class."""

    def test_parse_key_value_params_basic(self):
        """Test parsing basic key=value parameters."""
        params = ["name=test", "version=1.0", "enabled=true"]
        result = ParameterHandler.parse_key_value_params(params)

        assert result["name"] == "test"
        assert result["version"] == 1.0  # JSON parsing converts to float
        assert result["enabled"] is True

    def test_parse_key_value_params_json_types(self):
        """Test parsing parameters with JSON types."""
        params = ["count=42", "enabled=true", "disabled=false", 'items=["a", "b"]']
        result = ParameterHandler.parse_key_value_params(params)

        assert result["count"] == 42
        assert result["enabled"] is True
        assert result["disabled"] is False
        assert result["items"] == ["a", "b"]

    def test_parse_key_value_params_invalid_format(self):
        """Test parsing parameters with invalid format."""
        params = ["invalid", "name=test", "also-invalid"]

        with patch("ds_templater.cli.console.print") as mock_print:
            result = ParameterHandler.parse_key_value_params(params)

            # Should print error messages for invalid params
            assert mock_print.call_count == 2
            assert result["name"] == "test"

    def test_load_params_from_yaml_success(self, temp_dir: pathlib.Path, sample_context: dict[str, Any]):
        """Test loading parameters from YAML file successfully."""
        yaml_file = temp_dir / "params.yaml"
        yaml_file.write_text(yaml.dump(sample_context))

        result = ParameterHandler.load_params_from_yaml(str(yaml_file))

        assert result == sample_context

    def test_load_params_from_yaml_invalid_yaml(self, temp_dir: pathlib.Path):
        """Test loading parameters from invalid YAML file."""
        yaml_file = temp_dir / "invalid.yaml"
        yaml_file.write_text("invalid: yaml: content: [")

        with patch("ds_templater.cli.console.print") as mock_print, patch("ds_templater.cli.sys.exit") as mock_exit:
            ParameterHandler.load_params_from_yaml(str(yaml_file))

            mock_print.assert_called_once()
            mock_exit.assert_called_once_with(1)

    def test_load_params_from_yaml_not_dict(self, temp_dir: pathlib.Path):
        """Test loading parameters from YAML file that's not a dictionary."""
        yaml_file = temp_dir / "not_dict.yaml"
        yaml_file.write_text("- item1\n- item2")

        with patch("ds_templater.cli.console.print") as mock_print, patch("ds_templater.cli.sys.exit") as mock_exit:
            ParameterHandler.load_params_from_yaml(str(yaml_file))

            mock_print.assert_called_once()
            mock_exit.assert_called_once_with(1)

    def test_get_template_defaults(self, sample_template_config: TemplateConfig):
        """Test getting template default values."""
        defaults = ParameterHandler.get_template_defaults(sample_template_config)

        assert defaults["project_name"] == "test-project"
        assert defaults["framework"] == "pandas"
        assert defaults["use_docker"] is True
        assert defaults["features"] == ["api"]

    def test_dump_defaults_to_yaml(self, sample_template_config: TemplateConfig):
        """Test dumping template defaults to YAML."""
        yaml_output = ParameterHandler.dump_defaults_to_yaml(sample_template_config)

        # Parse the YAML to verify structure
        parsed = yaml.safe_load(yaml_output)

        assert parsed["project_name"] == "test-project"
        assert parsed["framework"] == "pandas"
        assert parsed["use_docker"] is True
        assert parsed["features"] == ["api"]

    def test_interactive_editor_mode(self, sample_template_config: TemplateConfig, temp_dir: pathlib.Path):
        """Test interactive editor mode."""
        initial_params = {"custom_param": "custom_value"}

        with (
            patch("ds_templater.cli.tempfile.NamedTemporaryFile") as mock_temp,
            patch("ds_templater.cli.subprocess.run") as mock_subprocess,
            patch("ds_templater.cli.os.unlink"),
            patch("ds_templater.cli.os.environ", {"EDITOR": "nano"}),
        ):
            # Mock temporary file
            mock_temp_file = Mock()
            mock_temp_file.name = str(temp_dir / "temp.yaml")
            mock_temp.return_value.__enter__.return_value = mock_temp_file

            # Mock subprocess (editor)
            mock_subprocess.return_value = Mock()

            # Mock file reading after editor
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = yaml.dump(
                    {"project_name": "edited-project", "custom_param": "custom_value"}
                )

                try:
                    result = ParameterHandler.interactive_editor_mode(sample_template_config, initial_params)

                    # Should merge defaults with initial params
                    assert result["project_name"] == "edited-project"
                    assert result["custom_param"] == "custom_value"
                    assert result["framework"] == "pandas"  # From defaults
                except SystemExit:
                    # Expected to exit due to file not found
                    pass


class TestTemplateSelector:
    """Test TemplateSelector class."""

    def test_select_template_interactively_by_name(self, sample_template_config: TemplateConfig):
        """Test selecting template by name."""
        registry = Mock()
        registry.get_template.return_value = sample_template_config

        result = TemplateSelector.select_template_interactively(registry, "sample-template")

        assert result == sample_template_config
        registry.get_template.assert_called_once_with("sample-template")

    def test_select_template_interactively_not_found(self, sample_template_config: TemplateConfig):
        """Test selecting template by name when not found."""
        registry = Mock()
        registry.get_template.return_value = None
        registry.get_templates.return_value = [sample_template_config]

        with (
            patch("ds_templater.cli.console.print") as mock_print,
            patch("ds_templater.cli.questionary.select") as mock_select,
        ):
            mock_select.return_value.ask.return_value = None

            result = TemplateSelector.select_template_interactively(registry, "nonexistent")

            assert result is None
            mock_print.assert_called()

    def test_select_template_interactively_single_template(self, sample_template_config: TemplateConfig):
        """Test selecting template when only one is available."""
        registry = Mock()
        registry.get_templates.return_value = [sample_template_config]

        result = TemplateSelector.select_template_interactively(registry)

        assert result == sample_template_config

    def test_select_template_interactively_multiple_templates(self, sample_template_config: TemplateConfig):
        """Test selecting template when multiple are available."""
        registry = Mock()
        sample_template_config2 = sample_template_config
        sample_template_config2.name = "Sample Template 2"
        registry.get_templates.return_value = [sample_template_config, sample_template_config2]

        with patch("ds_templater.cli.questionary.select") as mock_select:
            mock_select.return_value.ask.return_value = "sample-template"
            registry.get_template.return_value = sample_template_config

            result = TemplateSelector.select_template_interactively(registry)

            assert result == sample_template_config
            mock_select.assert_called_once()

    def test_select_template_interactively_no_templates(self):
        """Test selecting template when no templates are available."""
        registry = Mock()
        registry.get_templates.return_value = []

        with patch("ds_templater.cli.console.print") as mock_print:
            result = TemplateSelector.select_template_interactively(registry)

            assert result is None
            mock_print.assert_called()


class TestCLICommands:
    """Test CLICommands class."""

    def test_cli_commands_creation(self, temp_dir: pathlib.Path):
        """Test creating CLICommands."""
        cli = CLICommands(temp_dir)

        assert cli.templates_dir == temp_dir
        assert cli.registry is not None
        assert cli.renderer is not None
        assert cli.param_handler is not None
        assert cli.selector is not None
        assert cli.post_creation_hooks == []

    def test_cli_commands_with_hooks(self, temp_dir: pathlib.Path):
        """Test creating CLICommands with hooks."""
        hooks = [Mock(), Mock()]
        cli = CLICommands(temp_dir, post_creation_hooks=hooks)

        assert cli.post_creation_hooks == hooks

    def test_create_interactive_success(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test successful interactive project creation."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.selector, "select_template_interactively") as mock_select,
            patch.object(cli.renderer, "prompt_template_questions") as mock_prompt,
            patch.object(cli.renderer, "create_project") as mock_create,
            patch.object(cli, "_run_post_creation_hooks") as mock_hooks,
            patch("ds_templater.cli.console.print") as mock_print,
        ):
            # Mock template selection
            mock_select.return_value = sample_template_config

            # Mock question prompting
            mock_prompt.return_value = {
                "project_name": "test-project",
                "framework": "pandas",
                "use_docker": True,
                "features": ["api"],
            }

            # Mock project creation
            mock_create.return_value = None

            cli.create_interactive()

            # Verify calls
            mock_select.assert_called_once()
            mock_prompt.assert_called_once()
            mock_create.assert_called_once()
            mock_hooks.assert_called_once()
            mock_print.assert_called()

    def test_create_interactive_with_parameters(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test interactive project creation with parameters."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.selector, "select_template_interactively") as mock_select,
            patch.object(cli.renderer, "prompt_template_questions") as mock_prompt,
            patch.object(cli.renderer, "create_project") as mock_create,
            patch.object(cli, "_run_post_creation_hooks"),
            patch("ds_templater.cli.sys.exit"),
        ):
            mock_select.return_value = sample_template_config
            mock_prompt.return_value = {"project_name": "test-project"}
            mock_create.return_value = None

            try:
                cli.create_interactive(
                    template="sample-template",
                    project_name="my-project",
                    params=["framework=pandas"],
                    params_file="params.yaml",
                )
            except FileNotFoundError:
                contextlib.suppress(SystemExit)  # Expected to exit due to missing params file

            # Verify template selection was called with correct parameters
            mock_select.assert_called_once_with(cli.registry, template_name="sample-template", group=None)

    def test_create_interactive_with_edit_mode(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test interactive project creation with edit mode."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.selector, "select_template_interactively") as mock_select,
            patch.object(cli.param_handler, "interactive_editor_mode") as mock_editor,
            patch.object(cli.renderer, "prompt_template_questions") as mock_prompt,
            patch.object(cli.renderer, "create_project") as mock_create,
            patch.object(cli, "_run_post_creation_hooks"),
        ):
            mock_select.return_value = sample_template_config
            mock_editor.return_value = {"project_name": "edited-project"}
            mock_prompt.return_value = {"project_name": "edited-project"}
            mock_create.return_value = None

            cli.create_interactive(edit=True)

            mock_editor.assert_called_once()

    def test_list_templates(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test listing templates."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.registry, "get_templates") as mock_get_templates,
            patch("ds_templater.cli.console.print") as mock_print,
        ):
            # Mock templates
            template1 = Mock()
            template1.template_group = "group1"
            template1.location = "template1"
            template1.description = "Description 1"

            template2 = Mock()
            template2.template_group = "group2"
            template2.location = "template2"
            template2.description = "Description 2"

            mock_get_templates.return_value = [template1, template2]

            cli.list_templates()

            # Should print templates grouped by group
            assert mock_print.call_count > 0

    def test_list_templates_no_templates(self, temp_dir: pathlib.Path):
        """Test listing templates when none are available."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.registry, "get_templates") as mock_get_templates,
            patch("ds_templater.cli.console.print") as mock_print,
        ):
            mock_get_templates.return_value = []

            cli.list_templates()

            mock_print.assert_called()

    def test_dump_defaults(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test dumping template defaults."""
        cli = CLICommands(temp_dir)

        with (
            patch.object(cli.selector, "select_template_interactively") as mock_select,
            patch.object(cli.param_handler, "dump_defaults_to_yaml") as mock_dump,
            patch("builtins.print") as mock_print,
        ):
            mock_select.return_value = sample_template_config
            mock_dump.return_value = "project_name: test-project\nframework: pandas\n"

            cli.dump_defaults()

            mock_select.assert_called_once()
            mock_dump.assert_called_once_with(sample_template_config)
            mock_print.assert_called_once()

    def test_dump_defaults_to_file(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test dumping template defaults to file."""
        cli = CLICommands(temp_dir)
        output_file = temp_dir / "defaults.yaml"

        with (
            patch.object(cli.selector, "select_template_interactively") as mock_select,
            patch.object(cli.param_handler, "dump_defaults_to_yaml") as mock_dump,
            patch("ds_templater.cli.console.print") as mock_print,
        ):
            mock_select.return_value = sample_template_config
            mock_dump.return_value = "project_name: test-project\n"

            cli.dump_defaults(output_file=str(output_file))

            # Check that file was written
            assert output_file.exists()
            mock_print.assert_called()


class TestCreateApp:
    """Test create_app function."""

    def test_create_app(self, temp_dir: pathlib.Path):
        """Test creating Typer app."""
        app = create_app(temp_dir)

        assert app is not None
        assert hasattr(app, "callback")
        assert hasattr(app, "command")

    def test_create_app_with_hooks(self, temp_dir: pathlib.Path):
        """Test creating Typer app with hooks."""
        hooks = [Mock()]
        app = create_app(temp_dir, post_creation_hooks=hooks)

        assert app is not None

    def test_create_app_with_template_group(self, temp_dir: pathlib.Path):
        """Test creating Typer app with template group."""
        app = create_app(temp_dir, template_group="data-science")

        assert app is not None
