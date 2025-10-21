"""Tests for ds_templater.hooks module."""

import pathlib
from unittest.mock import Mock

from ds_templater.hooks import HookConfig


class TestHookConfig:
    """Test HookConfig class."""

    def test_hook_config_creation(self):
        """Test creating a HookConfig."""
        hook_func = Mock()
        config = HookConfig(
            hook=hook_func,
            name="test-hook",
            template_names=["template1", "template2"],
            template_groups=["group1"],
            exclude_names=["exclude1"],
            exclude_groups=["exclude_group1"],
        )

        assert config.hook == hook_func
        assert config.name == "test-hook"
        assert config.template_names == ["template1", "template2"]
        assert config.template_groups == ["group1"]
        assert config.exclude_names == ["exclude1"]
        assert config.exclude_groups == ["exclude_group1"]

    def test_hook_config_minimal_creation(self):
        """Test creating a HookConfig with minimal parameters."""
        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="minimal-hook")

        assert config.hook == hook_func
        assert config.name == "minimal-hook"
        assert config.template_names is None
        assert config.template_groups is None
        assert config.exclude_names is None
        assert config.exclude_groups is None

    def test_should_run_no_filters(self):
        """Test should_run with no filters (should always run)."""
        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="no-filter-hook")

        # Should run for any template
        assert config.should_run("any-template", "any-group") is True
        assert config.should_run("template1", "group1") is True
        assert config.should_run("template2", "group2") is True

    def test_should_run_exclude_names(self):
        """Test should_run with exclude_names filter."""
        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="exclude-names-hook", exclude_names=["exclude1", "exclude2"])

        # Should not run for excluded templates
        assert config.should_run("exclude1", "any-group") is False
        assert config.should_run("exclude2", "any-group") is False

        # Should run for non-excluded templates
        assert config.should_run("template1", "any-group") is True
        assert config.should_run("template3", "any-group") is True

    def test_should_run_exclude_groups(self):
        """Test should_run with exclude_groups filter."""
        hook_func = Mock()
        config = HookConfig(
            hook=hook_func, name="exclude-groups-hook", exclude_groups=["exclude_group1", "exclude_group2"]
        )

        # Should not run for excluded groups
        assert config.should_run("any-template", "exclude_group1") is False
        assert config.should_run("any-template", "exclude_group2") is False

        # Should run for non-excluded groups
        assert config.should_run("any-template", "group1") is True
        assert config.should_run("any-template", "group3") is True

    def test_should_run_template_names(self):
        """Test should_run with template_names filter."""
        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="template-names-hook", template_names=["template1", "template2"])

        # Should run only for specified templates
        assert config.should_run("template1", "any-group") is True
        assert config.should_run("template2", "any-group") is True

        # Should not run for other templates
        assert config.should_run("template3", "any-group") is False
        assert config.should_run("other-template", "any-group") is False

    def test_should_run_template_groups(self):
        """Test should_run with template_groups filter."""
        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="template-groups-hook", template_groups=["group1", "group2"])

        # Should run only for specified groups
        assert config.should_run("any-template", "group1") is True
        assert config.should_run("any-template", "group2") is True

        # Should not run for other groups
        assert config.should_run("any-template", "group3") is False
        assert config.should_run("any-template", "other-group") is False

    def test_should_run_combined_filters(self):
        """Test should_run with combined filters."""
        hook_func = Mock()
        config = HookConfig(
            hook=hook_func,
            name="combined-filters-hook",
            template_names=["template1", "template2"],
            template_groups=["group1", "group2"],
            exclude_names=["exclude1"],
            exclude_groups=["exclude_group1"],
        )

        # Should run: template1 in group1 (matches both name and group, not excluded)
        assert config.should_run("template1", "group1") is True

        # Should run: template2 in group2 (matches both name and group, not excluded)
        assert config.should_run("template2", "group2") is True

        # Should not run: template1 in group3 (name matches but group doesn't)
        assert config.should_run("template1", "group3") is False

        # Should not run: template3 in group1 (group matches but name doesn't)
        assert config.should_run("template3", "group1") is False

        # Should not run: exclude1 in group1 (matches name and group but is excluded)
        assert config.should_run("exclude1", "group1") is False

        # Should not run: template1 in exclude_group1 (matches name and group but group is excluded)
        assert config.should_run("template1", "exclude_group1") is False

    def test_should_run_exclude_takes_precedence(self):
        """Test that exclude filters take precedence over include filters."""
        hook_func = Mock()
        config = HookConfig(
            hook=hook_func,
            name="exclude-precedence-hook",
            template_names=["template1"],  # Include template1
            template_groups=["group1"],  # Include group1
            exclude_names=["template1"],  # But exclude template1
        )

        # Should not run even though template1 is in template_names
        # because it's also in exclude_names
        assert config.should_run("template1", "group1") is False

    def test_should_run_exclude_groups_takes_precedence(self):
        """Test that exclude_groups takes precedence over include filters."""
        hook_func = Mock()
        config = HookConfig(
            hook=hook_func,
            name="exclude-groups-precedence-hook",
            template_names=["template1"],  # Include template1
            template_groups=["group1"],  # Include group1
            exclude_groups=["group1"],  # But exclude group1
        )

        # Should not run even though template1 is in template_names and group1 is in template_groups
        # because group1 is also in exclude_groups
        assert config.should_run("template1", "group1") is False

    def test_hook_execution(self, mock_console: Mock):
        """Test that hook function is called with correct parameters."""
        project_path = pathlib.Path("/test/project")
        context = {"project_name": "test-project"}

        hook_func = Mock()
        config = HookConfig(hook=hook_func, name="test-hook")

        # Execute the hook
        config.hook(project_path, context, mock_console)

        # Verify hook was called with correct parameters
        hook_func.assert_called_once_with(project_path, context, mock_console)
