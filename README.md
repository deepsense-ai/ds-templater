# DS Templater

A templating system for creating data science projects and applications. This project provides a comprehensive framework for generating project structures, managing templates, and automating the creation of data science workflows.

## Features

### Template Management
- **Template Registry**: Register and manage multiple project templates
- **Jinja2 Integration**: Powerful templating with variable substitution and logic
- **Template Groups**: Organize templates by category (e.g., monorepo, package)
- **Project Classification**: Built-in classification system distinguishing between monorepo and package templates
- **Custom Hooks**: Extensible system for pre/post template rendering actions
- **Interactive Prompts**: User-friendly question system for template configuration

### Repository Management
- **Project Validation**: Ensure project structure follows best practices
- **Dependency Management**: Automated dependency tracking and updates
- **CLI Interface**: Easy-to-use command-line tools for project operations

## Architecture

DS Templater is built with a modular architecture consisting of five core components:
```
ds-templater/
├── src/ds_templater/  # Core templating engine
│   ├── cli.py         # Command-line interface
│   ├── config.py      # Configuration management
│   ├── hooks.py       # Template hooks system
│   ├── registry.py    # Template registry
│   └── renderer.py    # Jinja2 rendering engine
├── tests/             # Test suite
├── LICENSE            # MIT License
├── pyproject.toml     # Project configuration
├── uv.lock
└── README.md
```


### 1. Registry (`registry.py`)
The **Template Registry** is the central hub for managing templates. It provides:

- **Template Discovery**: Automatically scans directories for `template_config.py` files
- **Template Registration**: Manually register templates or load them from file paths
- **Template Organization**: Group templates by categories (monorepo, package, etc.)
- **Project Classification**: Built-in classification system that automatically categorizes templates into:
  - **Monorepo**: Templates for multi-package repositories with shared dependencies and tooling
  - **Package**: Templates for single-package projects with focused functionality
- **Default Template Management**: Set and retrieve default templates for each group
- **Template Lookup**: Find templates by name, location, or group

```python
# Initialize registry with templates directory
import pathlib
from ds_templater.registry import TemplateRegistry

registry = TemplateRegistry(pathlib.Path("path/to/templates/directory"))
registry.discover_templates()

# Get templates by group
monorepo_templates = registry.get_templates(group="monorepo")
package_templates = registry.get_templates(group="package")

# Set default template for a group
registry.set_default_template("monorepo", "my-monorepo-template")
registry.set_default_template("package", "my-package-template")
```

**Note**: The CLI automatically sets up default templates for both `monorepo` and `package` groups during initialization, making it easy to quickly access the most commonly used templates for each project type.

### 2. Config (`config.py`)
The **Configuration System** defines the structure and behavior of templates through:

- **Question Types**: Multiple interactive question types (text, list, multi-select, confirm)
- **Template Configuration**: Base class for defining template metadata and behavior
- **Context Building**: Custom logic for generating additional template context
- **File Inclusion Logic**: Control which files are included in generated projects
- **Conditional Directories**: Include/exclude directories based on user responses
- **Project Naming**: Custom logic for generating project directory names

```python
from ds_templater.config import ConfirmQuestion, ListQuestion,  MultiSelectQuestion, TemplateConfig, TextQuestion

class MyTemplateConfig(TemplateConfig):
    name = "My Data Science Project"
    description = "A complete data science project template"
    template_group = "data-science"

    questions = [
        TextQuestion("project_name", "What's your project name?"),
        ListQuestion("framework", "Choose framework:", ["pandas", "polars", "dask"]),
        MultiSelectQuestion("features", "Select features:", ["notebooks", "api", "dashboard"]),
        ConfirmQuestion("use_docker", "Use Docker?", default=True)
    ]

    def build_context(self, context):
        # Add custom context based on user answers
        context["project_slug"] = context["project_name"].lower().replace(" ", "-")
        return context

    def should_include_file(self, file_path, context):
        # Custom file inclusion logic
        if "api" not in context.get("features", []) and "api" in str(file_path):
            return False
        return True
```

### 3. Hooks (`hooks.py`)
The **Hook System** enables post-generation customization through:

- **Hook Configuration**: Define when and where hooks should run
- **Template Filtering**: Run hooks only for specific templates or groups
- **Exclusion Rules**: Skip hooks for certain templates
- **Rich Console Integration**: Access to formatted console output for user feedback

### 4. Renderer (`renderer.py`)
The **Template Renderer** handles the actual project generation:

- **Jinja2 Integration**: Full Jinja2 templating support with custom filters
- **Interactive Questioning**: Prompt users for template-specific questions
- **File Processing**: Handle both static files and Jinja2 templates (`.j2` files)
- **Directory Templating**: Support for dynamic directory names using Jinja2
- **Docker Compose Merging**: Intelligent merging of multiple docker-compose files
- **Progress Indicators**: Rich progress display during project creation
- **Project Tree Display**: Visual representation of generated project structure

```python
import pathlib
from ds_templater.renderer import TemplateRenderer
from ds_templater.config import TemplateConfig

class MyTemplateConfig(TemplateConfig):
  ...

renderer = TemplateRenderer()
my_template_config = MyTemplateConfig()
cli_args = {"project_name": "your-project-name"}

# Prompt for template questions
answers = renderer.prompt_template_questions(my_template_config, cli_args)

# Create project from template
renderer.create_project(
    template_config=my_template_config,
    template_path=pathlib.Path("templates/my-template"),
    project_path="/path/to/new-project",
    context=answers
)
```

### 5. CLI (`cli.py`)
The **Command Line Interface** module provides the building blocks for creating CLI applications:

- **ParameterHandler**: Handles parameter parsing and loading from various sources
- **TemplateSelector**: Manages interactive template selection logic
- **CLICommands**: Core command implementations for template operations
- **create_app()**: Factory function for creating Typer-based CLI applications

#### ParameterHandler
Handles multiple parameter input methods:
- **Key-Value Parsing**: Parse `key=value` parameters from command line
- **YAML Loading**: Load parameters from YAML configuration files
- **Editor Integration**: Open parameters in external editors for editing
- **Default Extraction**: Extract and format template default values

```python
from ds_templater.cli import ParameterHandler

# Parse command-line parameters
params = ParameterHandler.parse_key_value_params(["framework=pandas", "use_docker=true"])

# Load from YAML file
params = ParameterHandler.load_params_from_yaml("config.yaml")

# Get template defaults
defaults = ParameterHandler.get_template_defaults(template_config)
```

#### TemplateSelector
Provides interactive template selection:
- **Direct Selection**: Select templates by name
- **Interactive Menus**: Choose from available templates
- **Group Filtering**: Filter templates by category
- **Validation**: Ensure selected templates exist

```python
from ds_templater.cli import TemplateSelector

selector = TemplateSelector()
template = selector.select_template_interactively(registry, template_name="my-template")
```

#### CLICommands
Core command implementations:
- **Interactive Creation**: Full project creation workflow
- **Template Listing**: Display available templates
- **Default Dumping**: Export template configurations
- **Registry Management**: Handle template discovery and setup

```python
import pathlib
from ds_templater.cli import CLICommands

cli = CLICommands(templates_dir=pathlib.Path("path/to/templates"))
cli.create_interactive(template="my-template", project_name="My Project")
cli.list_templates(group="data-science")
```

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd ds-templater

# Install in development mode
uv sync
```

### Basic Usage

```python
import pathlib
from ds_templater import TemplateRegistry, TemplateConfig, TemplateRenderer

# Create template config
class MyTemplateConfig(TemplateConfig):
  ...

# Initialize the template registry
registry = TemplateRegistry(pathlib.Path("path/to/templates-directory"))

# Register a custom template
registry.register_template(MyTemplateConfig())

# Get available templates
templates = registry.get_templates(group="data-science")

# Get a specific template
template = registry.get_template("my-template")

# Use with renderer to create projects
renderer = TemplateRenderer()

renderer.create_project(template, pathlib.Path("templates/my-template"), "path/to/new-project", context)
```


## Development

### Prerequisites

- Python 3.13+
- UV package manager (recommended)

### Setup Development Environment

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Run linting
uv run ruff check .

# Format code
uv run ruff format .
```

### Adding New Templates

1. Create a template configuration class extending `TemplateConfig`
2. Define template questions and context variables
3. Register the template with the registry
4. Add template files to the appropriate directory

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass and code is properly formatted
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
