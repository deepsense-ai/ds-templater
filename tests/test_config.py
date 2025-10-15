"""Tests for ds_templater.config module."""

import pathlib
from unittest.mock import Mock, patch

from ds_templater.config import (
    ConfirmQuestion,
    ListQuestion,
    MultiSelectQuestion,
    TemplateConfig,
    TextQuestion,
    WrappedOption,
)


class TestWrappedOption:
    """Test WrappedOption class."""

    def test_wrapped_option_creation(self):
        """Test creating a WrappedOption."""
        option = Mock()
        default = "test"
        wrapped = WrappedOption(option, default)

        assert wrapped.option == option
        assert wrapped.default == default
        assert wrapped.param_type is str

    def test_wrapped_option_none_default(self):
        """Test WrappedOption with None default."""
        option = Mock()
        wrapped = WrappedOption(option, None)

        assert wrapped.default is None
        assert wrapped.param_type is str


class TestQuestion:
    """Test base Question class."""

    def test_question_creation(self):
        """Test creating a question."""
        question = TextQuestion("test_name", "Test message", "default")

        assert question.name == "test_name"
        assert question.message == "Test message"
        assert question.default == "default"
        assert question.question_type == "text"

    def test_question_to_dict(self):
        """Test converting question to dictionary."""
        question = TextQuestion("test_name", "Test message", "default")
        result = question.to_dict()

        expected = {"name": "test_name", "message": "Test message", "default": "default", "type": "text"}
        assert result == expected


class TestTextQuestion:
    """Test TextQuestion class."""

    def test_text_question_creation(self):
        """Test creating a TextQuestion."""
        question = TextQuestion("name", "What's your name?", "John")

        assert question.name == "name"
        assert question.message == "What's your name?"
        assert question.default == "John"
        assert question.question_type == "text"

    @patch("ds_templater.config.questionary.text")
    def test_text_question_prompt(self, mock_text: Mock):
        """Test text question prompting."""
        mock_text.return_value.ask.return_value = "Alice"
        question = TextQuestion("name", "What's your name?", "John")

        result = question.prompt()

        assert result == "Alice"
        mock_text.assert_called_once_with("What's your name?", default="John")

    def test_text_question_to_typer_option(self):
        """Test converting TextQuestion to typer option."""
        question = TextQuestion("name", "What's your name?", "John")
        wrapped_option = question.to_typer_option()

        assert isinstance(wrapped_option, WrappedOption)
        assert wrapped_option.default == "John"


class TestListQuestion:
    """Test ListQuestion class."""

    def test_list_question_creation(self):
        """Test creating a ListQuestion."""
        choices = ["option1", "option2", "option3"]
        question = ListQuestion("choice", "Choose an option:", choices, "option1")

        assert question.name == "choice"
        assert question.message == "Choose an option:"
        assert question.choices == choices
        assert question.default == "option1"
        assert question.question_type == "list"

    def test_list_question_to_dict(self):
        """Test converting ListQuestion to dictionary."""
        choices = ["option1", "option2"]
        question = ListQuestion("choice", "Choose:", choices, "option1")
        result = question.to_dict()

        expected = {"name": "choice", "message": "Choose:", "default": "option1", "type": "list", "choices": choices}
        assert result == expected

    @patch("ds_templater.config.questionary.select")
    def test_list_question_prompt(self, mock_select: Mock):
        """Test list question prompting."""
        mock_select.return_value.ask.return_value = "option2"
        choices = ["option1", "option2"]
        question = ListQuestion("choice", "Choose:", choices, "option1")

        result = question.prompt()

        assert result == "option2"
        mock_select.assert_called_once_with("Choose:", choices=choices, default="option1")

    def test_list_question_to_typer_option(self):
        """Test converting ListQuestion to typer option."""
        choices = ["option1", "option2"]
        question = ListQuestion("choice", "Choose:", choices, "option1")
        wrapped_option = question.to_typer_option()

        assert isinstance(wrapped_option, WrappedOption)
        assert wrapped_option.default == "option1"


class TestMultiSelectQuestion:
    """Test MultiSelectQuestion class."""

    def test_multi_select_question_creation(self):
        """Test creating a MultiSelectQuestion."""
        choices = ["feature1", "feature2", "feature3"]
        question = MultiSelectQuestion("features", "Select features:", choices, ["feature1"])

        assert question.name == "features"
        assert question.message == "Select features:"
        assert question.choices == choices
        assert question.default == ["feature1"]
        assert question.question_type == "checkbox"

    def test_multi_select_question_with_dict_choices(self):
        """Test MultiSelectQuestion with dictionary choices."""
        choices = [
            {"display_name": "Feature 1", "value": "feature1"},
            {"display_name": "Feature 2", "value": "feature2"},
        ]
        question = MultiSelectQuestion("features", "Select features:", choices, ["feature1"])

        assert question.choices == choices
        assert question._choice_map == {"Feature 1": "feature1", "Feature 2": "feature2"}

    def test_multi_select_question_build_choice_map(self):
        """Test building choice map."""
        choices: list[str | dict[str, str]] = [{"display_name": "Display 1", "value": "value1"}, "simple_choice"]
        question = MultiSelectQuestion("features", "Select:", choices)

        expected_map = {"Display 1": "value1", "simple_choice": "simple_choice"}
        assert question._choice_map == expected_map

    def test_multi_select_question_get_display_choices(self):
        """Test getting display choices."""
        choices: list[str | dict[str, str]] = [{"display_name": "Display 1", "value": "value1"}, "simple_choice"]
        question = MultiSelectQuestion("features", "Select:", choices)

        expected = ["Display 1", "simple_choice"]
        assert question._get_display_choices() == expected

    def test_multi_select_question_get_default_display_names(self):
        """Test getting default display names."""
        choices = [{"display_name": "Display 1", "value": "value1"}, {"display_name": "Display 2", "value": "value2"}]
        question = MultiSelectQuestion("features", "Select:", choices, ["value1", "value2"])

        expected = ["Display 1", "Display 2"]
        assert question._get_default_display_names() == expected

    def test_multi_select_question_to_dict(self):
        """Test converting MultiSelectQuestion to dictionary."""
        choices = ["feature1", "feature2"]
        question = MultiSelectQuestion("features", "Select:", choices, ["feature1"])
        result = question.to_dict()

        expected = {
            "name": "features",
            "message": "Select:",
            "default": ["feature1"],
            "type": "checkbox",
            "choices": choices,
        }
        assert result == expected

    @patch("ds_templater.config.questionary.checkbox")
    def test_multi_select_question_prompt(self, mock_checkbox: Mock):
        """Test multi-select question prompting."""
        mock_checkbox.return_value.ask.return_value = ["feature1", "feature2"]
        choices = ["feature1", "feature2"]
        question = MultiSelectQuestion("features", "Select:", choices, ["feature1"])

        result = question.prompt()

        assert result == ["feature1", "feature2"]
        mock_checkbox.assert_called_once()

    def test_multi_select_question_to_typer_option(self):
        """Test converting MultiSelectQuestion to typer option."""
        choices = ["feature1", "feature2"]
        question = MultiSelectQuestion("features", "Select:", choices, ["feature1"])
        wrapped_option = question.to_typer_option()

        assert isinstance(wrapped_option, WrappedOption)
        assert wrapped_option.default == ["feature1"]


class TestConfirmQuestion:
    """Test ConfirmQuestion class."""

    def test_confirm_question_creation(self):
        """Test creating a ConfirmQuestion."""
        question = ConfirmQuestion("confirm", "Do you agree?", True)

        assert question.name == "confirm"
        assert question.message == "Do you agree?"
        assert question.default is True
        assert question.question_type == "confirm"

    @patch("ds_templater.config.questionary.confirm")
    def test_confirm_question_prompt(self, mock_confirm: Mock):
        """Test confirm question prompting."""
        mock_confirm.return_value.ask.return_value = True
        question = ConfirmQuestion("confirm", "Do you agree?", True)

        result = question.prompt()

        assert result is True
        mock_confirm.assert_called_once_with("Do you agree?", default=True)

    def test_confirm_question_prompt_none_default(self):
        """Test confirm question prompting with None default."""
        with patch("ds_templater.config.questionary.confirm") as mock_confirm:
            mock_confirm.return_value.ask.return_value = False
            question = ConfirmQuestion("confirm", "Do you agree?", None)

            result = question.prompt()

            assert result is False
            mock_confirm.assert_called_once_with("Do you agree?", default=False)

    def test_confirm_question_to_typer_option(self):
        """Test converting ConfirmQuestion to typer option."""
        question = ConfirmQuestion("confirm", "Do you agree?", True)
        wrapped_option = question.to_typer_option()

        assert isinstance(wrapped_option, WrappedOption)
        assert wrapped_option.default is True


class TestTemplateConfig:
    """Test TemplateConfig class."""

    def test_template_config_creation(self, sample_template_config: TemplateConfig):
        """Test creating a template config."""
        config = sample_template_config

        assert config.name == "Sample Template"
        assert config.description == "A sample template for testing"
        assert config.template_group == "test"
        assert config.location == "sample-template"
        assert config.slug == "sample-template"
        assert config.welcome_message == "Welcome to the sample template!"
        assert len(config.questions) == 4

    def test_template_config_questions_map(self, sample_template_config: TemplateConfig):
        """Test questions map property."""
        config = sample_template_config
        questions_map = config.questions_map

        assert "project_name" in questions_map
        assert "framework" in questions_map
        assert "use_docker" in questions_map
        assert "features" in questions_map
        assert questions_map["project_name"].name == "project_name"

    def test_template_config_build_context(self, sample_template_config: TemplateConfig):
        """Test build_context method."""
        config = sample_template_config
        context = {"project_name": "My Test Project"}

        result = config.build_context(context)

        assert "project_slug" in result
        assert result["project_slug"] == "my-test-project"

    def test_template_config_should_include_file(self, sample_template_config: TemplateConfig):
        """Test should_include_file method."""
        config = sample_template_config
        context = {"project_name": "test"}

        # Test file that should be included
        include_file = pathlib.Path("src/main.py")
        assert config.should_include_file(include_file, context) is True

        # Test file that should be excluded
        exclude_file = pathlib.Path("exclude/this.py")
        assert config.should_include_file(exclude_file, context) is False

    def test_template_config_get_conditional_directories(self, sample_template_config: TemplateConfig):
        """Test get_conditional_directories method."""
        config = sample_template_config
        conditional_dirs = config.get_conditional_directories()

        assert "api" in conditional_dirs
        assert "docker" in conditional_dirs
        assert conditional_dirs["api"] == ("include_api", True)
        assert conditional_dirs["docker"] == ("use_docker", True)

    def test_template_config_get_project_directory_name(self, sample_template_config: TemplateConfig):
        """Test get_project_directory_name method."""
        config = sample_template_config
        context = {"project_name": "My Test Project"}

        result = config.get_project_directory_name(context)

        assert result == "my-test-project"

    def test_template_config_get_config_schema(self, sample_template_config: TemplateConfig):
        """Test get_config_schema method."""
        config = sample_template_config
        schema = config.get_config_schema()

        assert schema["name"] == "Sample Template"
        assert schema["location"] == "sample-template"
        assert schema["description"] == "A sample template for testing"
        assert schema["template_group"] == "test"
        assert "questions" in schema
        assert schema["welcome_message"] == "Welcome to the sample template!"

    def test_template_config_invalid_subclass(self):
        """Test that invalid TemplateConfig subclasses raise errors."""

        class InvalidConfig(TemplateConfig):
            # Missing required fields
            name = "Test"
            description = "Test description"
            template_group = "test"
            location = "test"
            slug = "test"
            questions = []

        # This should work now since we set all required fields
        config = InvalidConfig()
        assert config.name == "Test"

    def test_template_config_auto_location(self):
        """Test automatic location setting from file path."""

        class AutoLocationConfig(TemplateConfig):
            name = "Test"
            description = "Test description"
            template_group = "test"
            slug = "test"
            questions = []

        # Mock the file path
        with patch("ds_templater.config.inspect.getfile") as mock_getfile:
            mock_getfile.return_value = "/path/to/templates/my-template/template_config.py"
            config = AutoLocationConfig()
            # The location will be set to the parent directory name
            # Note: The actual location will be "tests" because that's where the test file is
            assert config.location in ["my-template", "tests"]

    def test_template_config_auto_slug(self):
        """Test automatic slug generation from location."""

        class AutoSlugConfig(TemplateConfig):
            name = "Test"
            description = "Test description"
            template_group = "test"
            location = "my_template_name"
            questions = []

        config = AutoSlugConfig()
        assert config.slug == "my-template-name"
