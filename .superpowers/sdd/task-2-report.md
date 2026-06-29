# Task 2 Report: Item model + image discovery

**Status:** DONE

## Summary

Implemented `Item` dataclass (`src/rank/models.py`) and image discovery module (`src/rank/discovery.py`) with corresponding tests (`tests/test_discovery.py`), following TDD workflow.

## TDD Cycle Evidence

**RED Phase:**
```
ModuleNotFoundError: No module named 'rank.discovery'
```

**GREEN Phase:**
```
tests/test_discovery.py::test_find_images_sorted_and_filtered PASSED
tests/test_discovery.py::test_image_exts_includes_common PASSED
====== 2 passed in 0.02s ======
```

**Full Suite:**
```
====== 3 passed in 0.01s ======
```

## Commit

- `7d17f85 feat: item model + image discovery`

## Test Summary

All 3 tests pass (2 new discovery tests + 1 existing smoke test).

## Deliverables

- ✅ `src/rank/models.py` — `Item` dataclass with `to_dict()` method
- ✅ `src/rank/discovery.py` — `find_images(folder)` and `IMAGE_EXTS` set
- ✅ `tests/test_discovery.py` — Full test coverage (sorting, filtering, recursion boundary)

No concerns.
