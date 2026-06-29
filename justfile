set positional-arguments

# List available commands
default:
    @just --list

# Install deps into the uv-managed venv
install:
    uv sync

# Run the test suite
test:
    uv run pytest -q

# Run rank against a folder (PATH defaults to cwd), e.g. just run path/to/imgs --mode swipe
run *ARGS:
    uv run rank "$@"
