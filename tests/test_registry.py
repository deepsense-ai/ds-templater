"""Tests for ds_templater.registry module."""

import pathlib
from unittest.mock import Mock, patch

import pytest

from ds_templater.config import TemplateConfig
from ds_templater.registry import TemplateRegistry


class TestTemplateRegistry:
    """Test TemplateRegistry class."""

    def test_registry_creation_without_directory(self):
        """Test creating registry without templates directory."""
        registry = TemplateRegistry()

        assert registry.templates_dir is None
        assert registry._templates == {}
        assert registry._default_groups == {}

    def test_registry_creation_with_directory(self, temp_dir: pathlib.Path):
        """Test creating registry with templates directory."""
        registry = TemplateRegistry(temp_dir)

        assert registry.templates_dir == temp_dir
        assert registry._templates == {}
        assert registry._default_groups == {}

    def test_register_template(self, sample_template_config: TemplateConfig):
        """Test registering a template."""
        registry = TemplateRegistry()

        registry.register_template(sample_template_config)

        assert sample_template_config.location in registry._templates
        assert registry._templates[sample_template_config.location] == sample_template_config

    def test_register_template_from_path_success(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test registering template from file path successfully."""
        # Create template directory structure
        template_dir = temp_dir / "test-template"
        template_dir.mkdir()
        config_file = template_dir / "template_config.py"

        # Create a mock template config file
        config_content = """
from ds_templater.config import TemplateConfig, TextQuestion

class TestTemplateConfig(TemplateConfig):
    name = "Test Template"
    description = "A test template"
    template_group = "test"
    location = "test-template"
    slug = "test-template"
    questions = [TextQuestion("name", "What's your name?")]

config = TestTemplateConfig()
"""
        config_file.write_text(config_content)

        registry = TemplateRegistry()

        with (
            patch("ds_templater.registry.importlib.util.spec_from_file_location") as mock_spec,
            patch("ds_templater.registry.importlib.util.module_from_spec") as mock_module,
            patch("ds_templater.registry.sys.modules"),
        ):
            # Mock the module loading
            mock_spec.return_value = Mock()
            mock_spec.return_value.loader = Mock()
            mock_module.return_value = Mock()
            mock_module.return_value.config = sample_template_config

            result = registry.register_template_from_path(template_dir)

            assert result == sample_template_config
            assert sample_template_config.location in registry._templates

    def test_register_template_from_path_no_config_file(self, temp_dir: pathlib.Path):
        """Test registering template from path when config file doesn't exist."""
        template_dir = temp_dir / "test-template"
        template_dir.mkdir()

        registry = TemplateRegistry()

        result = registry.register_template_from_path(template_dir)

        assert result is None
        assert len(registry._templates) == 0

    def test_register_template_from_path_load_error(self, temp_dir: pathlib.Path):
        """Test registering template from path when loading fails."""
        template_dir = temp_dir / "test-template"
        template_dir.mkdir()
        config_file = template_dir / "template_config.py"
        config_file.write_text("invalid python code")

        registry = TemplateRegistry()

        result = registry.register_template_from_path(template_dir)

        assert result is None
        assert len(registry._templates) == 0

    def test_discover_templates(self, temp_dir: pathlib.Path, sample_template_config: TemplateConfig):
        """Test discovering templates in directory."""
        # Create template directories
        template1_dir = temp_dir / "template1"
        template1_dir.mkdir()
        config1_file = template1_dir / "template_config.py"
        config1_file.write_text("# Template 1 config")

        template2_dir = temp_dir / "template2"
        template2_dir.mkdir()
        config2_file = template2_dir / "template_config.py"
        config2_file.write_text("# Template 2 config")

        registry = TemplateRegistry(temp_dir)

        with patch.object(registry, "register_template_from_path") as mock_register:
            mock_register.return_value = sample_template_config

            registry.discover_templates()

            assert mock_register.call_count == 2
            mock_register.assert_any_call(template1_dir)
            mock_register.assert_any_call(template2_dir)

    def test_discover_templates_no_directory(self):
        """Test discovering templates when directory doesn't exist."""
        registry = TemplateRegistry(pathlib.Path("/nonexistent"))

        # Should not raise an error
        registry.discover_templates()

    def test_get_template(self, sample_template_config: TemplateConfig):
        """Test getting a template by location."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        result = registry.get_template(sample_template_config.location)

        assert result == sample_template_config

    def test_get_template_not_found(self):
        """Test getting a template that doesn't exist."""
        registry = TemplateRegistry()

        result = registry.get_template("nonexistent")

        assert result is None

    def test_get_templates_all(self, sample_template_config: TemplateConfig):
        """Test getting all templates."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        # Create another template
        another_config = TemplateConfig()
        another_config.name = "Another Template"
        another_config.description = "Another description"
        another_config.template_group = "other"
        another_config.location = "another-template"
        another_config.slug = "another-template"
        another_config.questions = []
        registry.register_template(another_config)

        templates = registry.get_templates()

        assert len(templates) == 2
        assert sample_template_config in templates
        assert another_config in templates

    def test_get_templates_by_group(self, sample_template_config: TemplateConfig):
        """Test getting templates filtered by group."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        # Create another template in different group
        another_config = TemplateConfig()
        another_config.name = "Another Template"
        another_config.description = "Another description"
        another_config.template_group = "other"
        another_config.location = "another-template"
        another_config.slug = "another-template"
        another_config.questions = []
        registry.register_template(another_config)

        test_templates = registry.get_templates(group="test")
        other_templates = registry.get_templates(group="other")

        assert len(test_templates) == 1
        assert test_templates[0] == sample_template_config

        assert len(other_templates) == 1
        assert other_templates[0] == another_config

    def test_get_templates_nonexistent_group(self, sample_template_config: TemplateConfig):
        """Test getting templates for nonexistent group."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        templates = registry.get_templates(group="nonexistent")

        assert len(templates) == 0

    def test_get_groups(self, sample_template_config: TemplateConfig):
        """Test getting all unique template groups."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        # Create another template in different group
        another_config = TemplateConfig()
        another_config.name = "Another Template"
        another_config.description = "Another description"
        another_config.template_group = "other"
        another_config.location = "another-template"
        another_config.slug = "another-template"
        another_config.questions = []
        registry.register_template(another_config)

        groups = registry.get_groups()

        assert "test" in groups
        assert "other" in groups
        assert len(groups) == 2
        assert groups == sorted(groups)  # Should be sorted

    def test_set_default_template(self, sample_template_config: TemplateConfig):
        """Test setting default template for a group."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        registry.set_default_template("test", sample_template_config.location)

        assert registry._default_groups["test"] == sample_template_config.location

    def test_set_default_template_not_found(self, sample_template_config: TemplateConfig):
        """Test setting default template that doesn't exist."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        with pytest.raises(ValueError, match="Template 'nonexistent' not found"):
            registry.set_default_template("test", "nonexistent")

    def test_set_default_template_wrong_group(self, sample_template_config: TemplateConfig):
        """Test setting default template for wrong group."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        with pytest.raises(ValueError, match="Template 'sample-template' belongs to group 'test', not 'other'"):
            registry.set_default_template("other", sample_template_config.location)

    def test_get_default_template(self, sample_template_config: TemplateConfig):
        """Test getting default template for a group."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)
        registry.set_default_template("test", sample_template_config.location)

        result = registry.get_default_template("test")

        assert result == sample_template_config

    def test_get_default_template_not_set(self, sample_template_config: TemplateConfig):
        """Test getting default template when none is set."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)

        result = registry.get_default_template("test")

        assert result is None

    def test_clear(self, sample_template_config: TemplateConfig):
        """Test clearing all registered templates."""
        registry = TemplateRegistry()
        registry.register_template(sample_template_config)
        registry.set_default_template("test", sample_template_config.location)

        registry.clear()

        assert len(registry._templates) == 0
        assert len(registry._default_groups) == 0
