### Task 1: Project scaffold

**Files:**
- Create: `~/projects/personal/rank/pyproject.toml`
- Create: `~/projects/personal/rank/justfile`
- Create: `~/projects/personal/rank/.gitignore`
- Create: `~/projects/personal/rank/README.md`
- Create: `~/projects/personal/rank/src/rank/__init__.py`
- Test: `~/projects/personal/rank/tests/test_smoke.py`

**Interfaces:**
- Produces: package `rank` importable with `rank.__version__ : str`.

- [ ] **Step 1: Create the repo and git init**

```bash
mkdir -p ~/projects/personal/rank/src/rank ~/projects/personal/rank/tests ~/projects/personal/rank/src/rank/web
cd ~/projects/personal/rank && git init -q
```

- [ ] **Step 2: Write `pyproject.toml`**

```toml
[project]
name = "rank"
version = "0.1.0"
description = "Reusable local CLI + web app to rate/rank a folder of images (swipe/score/pairwise/listwise)."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110",
    "uvicorn[standard]>=0.29",
    "typer>=0.12",
    "pyyaml>=6.0",
]

[project.scripts]
rank = "rank.cli:main"

[dependency-groups]
dev = ["pytest>=8.0", "httpx>=0.27"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/rank"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

- [ ] **Step 3: Write `.gitignore`**

```
.venv/
__pycache__/
*.pyc
uv.lock
.pytest_cache/
```

(Note: keep `uv.lock` ignored to match the lightweight sibling tooling; the project is a personal tool.)

- [ ] **Step 4: Write `justfile`**

```just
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
```

- [ ] **Step 5: Write `src/rank/__init__.py`**

```python
__version__ = "0.1.0"
```

- [ ] **Step 6: Write a minimal `README.md`**

```markdown
# rank

Reusable local CLI + web app to rate/rank a folder of images.

Modes: swipe · score · pairwise · listwise. Output: `rank.json` (resumable) + `rank-report.md`.

## Usage

    cd folder-of-images/
    uv run rank                 # zero-config: autodetect images + captions
    uv run rank --mode pairwise
    uv run rank --filter bucket=yes --mode listwise

See `just --list` for commands.
```

- [ ] **Step 7: Write the failing smoke test** — `tests/test_smoke.py`

```python
import rank


def test_version_present():
    assert isinstance(rank.__version__, str)
    assert rank.__version__
```

- [ ] **Step 8: Sync deps and run the test**

Run: `cd ~/projects/personal/rank && uv sync && uv run pytest tests/test_smoke.py -v`
Expected: PASS (1 test).

- [ ] **Step 9: Commit**

```bash
cd ~/projects/personal/rank
git add -A
git commit -m "chore: scaffold rank project (uv + just + pytest)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

