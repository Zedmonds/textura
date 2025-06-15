# Contributor Guidelines

## Development Environment Setup

1. **Prerequisites**
   - Python 3.12 or higher
   - [uv](https://github.com/astral-sh/uv) - Python package and environment manager
   - Git

2. **Clone the Repository**
   ```bash
   git clone https://github.com/yourusername/textura.git
   cd textura
   ```

3. **Set Up Virtual Environment**
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

4. **Install Dependencies**
   ```bash
   uv pip install -e ".[dev]"
   ```

## Local Development Workflow

### Code Formatting and Linting

Run these commands manually before committing changes:

1. **Code Formatting with Black**
   ```bash
   uv run black .
   ```

2. **Import Sorting with isort**
   ```bash
   uv run isort .
   ```

3. **Linting with Ruff**
   ```bash
   uv run ruff check .
   ```

4. **Type Checking with mypy**
   ```bash
   uv run mypy .
   ```

### Testing

1. **Run Tests**
   ```bash
   uv run pytest
   ```

2. **Run Tests with Coverage**
   ```bash
   uv run pytest --cov=textura --cov-report=term-missing
   ```

## Before Submitting a Pull Request

1. **Run All Checks**
   Ensure all the following commands complete successfully:
   ```bash
   uv run black .
   uv run isort .
   uv run ruff check .
   uv run mypy .
   uv run pytest
   ```

2. **Update Documentation**
   - Update any relevant documentation
   - Ensure docstrings are up to date

3. **Commit Message Guidelines**
   Follow [Conventional Commits](https://www.conventionalcommits.org/) specification:
   ```
   type(scope): short description
   
   Detailed description if needed
   
   Closes #123
   ```
   
   Common types:
   - `feat`: New feature
   - `fix`: Bug fix
   - `docs`: Documentation changes
   - `style`: Code style/formatting
   - `refactor`: Code changes that neither fix bugs nor add features
   - `perf`: Performance improvements
   - `test`: Adding or modifying tests
   - `chore`: Other changes

## PR Guidelines

1. **Title**
   - Use the same format as commit messages
   - Example: `feat: add new feature to process documents`

2. **Description**
   - Clearly describe the purpose of the changes
   - Reference any related issues
   - Include test results or any other relevant information

3. **Testing**
   Include the output of the following commands in your PR description:
   ```bash
   uv run ruff check .
   uv run pytest -v
   ```
   
   If any command fails due to environment issues, note the failure in the **Testing** section rather than omitting it.

## Getting Help

If you encounter any issues:
1. Check the project's [README.md](README.md) for additional setup instructions
2. Search the [issue tracker](https://github.com/yourusername/textura/issues) for similar issues
3. Open a new issue if needed
