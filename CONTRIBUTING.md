# Contributing to Textura

Thank you for your interest in contributing to Textura! We welcome contributions from everyone. This document provides guidelines for contributing to the project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Code Style](#code-style)
- [Testing](#testing)
- [Pull Request Process](#pull-request-process)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Enhancements](#suggesting-enhancements)
- [Code of Conduct](#code-of-conduct-1)

## Code of Conduct

This project and everyone participating in it is governed by our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Getting Started

1. **Fork the repository**
   - Click the "Fork" button in the top-right corner of the repository page
   - Clone your forked repository to your local machine
   ```bash
   git clone https://github.com/your-username/textura.git
   cd textura
   ```

2. **Set up the development environment**
   - Install Python 3.12 or higher
   - Install [uv](https://github.com/astral-sh/uv) for package management
   - Set up the virtual environment:
     ```bash
     uv venv
     source .venv/bin/activate  # On Windows: .venv\Scripts\activate
     ```
   - Install development dependencies:
     ```bash
     uv pip install -e ".[dev]"
     ```

## Development Workflow

1. **Create a new branch**
   ```bash
   git checkout -b feature/your-feature-name  # or bugfix/your-bugfix-name
   ```

2. **Make your changes**
   - Follow the [code style guidelines](#code-style)
   - Write tests for new features
   - Update documentation as needed

3. **Run tests and linters**
   ```bash
   # Run tests
   uv run pytest
   
   # Run linters
   uv run black .
   uv run isort .
   uv run ruff check .
   uv run mypy .
   ```

4. **Commit your changes**
   - Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification
   - Write clear, concise commit messages
   - Example:
     ```
     feat: add new document processing feature
     
     - Implemented new processor for markdown files
     - Added tests for the new processor
     - Updated documentation
     
     Closes #123
     ```

## Code Style

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) style guide
- Use type hints for all functions and methods
- Keep functions small and focused on a single responsibility
- Write docstrings for all public functions, classes, and modules
- Maximum line length is 88 characters (Black's default)

## Testing

- Write tests for all new features and bug fixes
- Keep test files in the `tests/` directory
- Test files should be named `test_*.py`
- Use descriptive test function names
- Include both unit and integration tests
- Run tests with `uv run pytest`

## Pull Request Process

1. Ensure all tests pass locally
2. Update the documentation if needed
3. Run all linters and fix any issues
4. Push your changes to your fork
5. Open a pull request against the `main` branch
6. Fill out the PR template with details about your changes
7. Include test results in your PR description
8. Address any code review feedback

## Reporting Bugs

If you find a bug, please open an issue and include:

- **Title**: Clear and descriptive title
- **Description**: Detailed description of the issue
- **Steps to Reproduce**: Step-by-step instructions
- **Expected Behavior**: What you expected to happen
- **Actual Behavior**: What actually happened
- **Environment**:
  - OS: [e.g., Windows 10, macOS 12.0, Ubuntu 20.04]
  - Python version: [e.g., 3.12.0]
  - Textura version: [e.g., 0.1.0]
- **Screenshots/Logs**: If applicable

## Suggesting Enhancements

We welcome suggestions for improvements! Please open an issue with:

- **Title**: Clear and descriptive title
- **Description**: Detailed description of the enhancement
- **Motivation**: Why this would be valuable
- **Examples**: Any relevant examples or mockups
- **Alternatives**: Any alternative solutions you've considered

## Code of Conduct

This project follows the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/) Code of Conduct. By participating, you are expected to uphold this code. Please report any unacceptable behavior to the project maintainers.

## Getting Help

If you need help or have questions:
1. Check the [documentation](README.md)
2. Search the [issue tracker](https://github.com/yourusername/textura/issues)
3. Open a new issue if your question hasn't been answered

We appreciate your contributions and look forward to collaborating with you!
