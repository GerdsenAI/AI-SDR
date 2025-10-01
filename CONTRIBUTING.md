# Contributing to AD-SDR

Thank you for your interest in contributing to AD-SDR! This document provides guidelines and instructions for contributing to the project.

## Code of Conduct

Please be respectful and constructive in all interactions. We aim to maintain a welcoming environment for all contributors.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR-USERNAME/AD-SDR.git
   cd AD-SDR
   ```
3. **Create a branch** for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

### Prerequisites
- Python 3.8 or higher
- RTL-SDR hardware (for hardware testing)
- RTL-SDR drivers installed

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Running Tests
```bash
# Run all tests
python -m pytest test_*.py -v

# Run with coverage
python -m pytest test_*.py -v --cov=. --cov-report=html

# Run specific test file
python -m pytest test_ai_processor.py -v
```

### Code Quality
Before submitting, ensure your code passes quality checks:

```bash
# Format code with Black
black *.py

# Sort imports with isort
isort *.py

# Lint with flake8
flake8 *.py

# Run pylint
pylint *.py
```

## Making Changes

### Coding Standards
- Follow PEP 8 style guidelines
- Use meaningful variable and function names
- Add docstrings to all functions, classes, and modules
- Keep functions focused and concise
- Add type hints where appropriate

### Commit Messages
Write clear, descriptive commit messages:
```
Add feature: Brief description

More detailed explanation of what changed and why.
Include any relevant issue numbers.
```

Good commit message examples:
- `Add logging to SDR controller methods`
- `Fix: Correct frequency conversion in AI processor`
- `Docs: Update README with installation instructions`

### Adding Features
1. Discuss major changes by opening an issue first
2. Write tests for new functionality
3. Update documentation (README, docstrings, etc.)
4. Ensure all tests pass
5. Run code quality checks

### Fixing Bugs
1. Write a test that reproduces the bug
2. Fix the bug
3. Verify the test now passes
4. Add logging if appropriate

## Testing Guidelines

### Unit Tests
- Test individual functions and methods
- Use mocking for external dependencies (hardware, network)
- Aim for high code coverage (>80%)

### Integration Tests
- Test interaction between modules
- Verify end-to-end workflows
- Test error handling

### Test File Naming
- Unit tests: `test_<module_name>.py`
- Integration tests: `test_integration.py`

## Documentation

### Code Documentation
- Add docstrings to all public functions and classes
- Use Google-style docstrings:
  ```python
  def function(arg1, arg2):
      """Brief description.
      
      More detailed description if needed.
      
      Args:
          arg1: Description of arg1
          arg2: Description of arg2
          
      Returns:
          Description of return value
          
      Raises:
          ExceptionType: When this exception is raised
      """
  ```

### README Updates
Update the README.md if you:
- Add new features
- Change usage instructions
- Modify configuration options
- Add dependencies

## Pull Request Process

1. **Update tests**: Ensure all tests pass and add new tests if needed
2. **Update documentation**: Keep docs in sync with code changes
3. **Run quality checks**: Format code and fix linting issues
4. **Create pull request**: 
   - Use a clear, descriptive title
   - Reference any related issues
   - Describe what changed and why
   - Include screenshots for UI changes
5. **Respond to feedback**: Address review comments promptly

### PR Checklist
- [ ] Tests pass locally
- [ ] Code follows project style guidelines
- [ ] Documentation updated
- [ ] Commits are clear and logical
- [ ] No merge conflicts

## Project Structure

```
AD-SDR/
├── app.py              # Flask web application
├── sdr_controller.py   # RTL-SDR hardware interface
├── ai_processor.py     # Natural language processing
├── scanner.py          # Police scanner functionality
├── stream_server.py    # Audio streaming server
├── test_*.py          # Unit and integration tests
├── templates/         # HTML templates
├── .github/           # GitHub Actions workflows
└── README.md          # Project documentation
```

## Getting Help

- **Questions**: Open a GitHub issue with the `question` label
- **Bugs**: Open a GitHub issue with the `bug` label
- **Feature requests**: Open a GitHub issue with the `enhancement` label

## License

By contributing, you agree that your contributions will be licensed under the same license as the project (MIT License).

## Recognition

Contributors will be acknowledged in the project README. Thank you for helping make AD-SDR better!
