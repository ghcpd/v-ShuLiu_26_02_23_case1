# Task: Clean Up Exception Messages in prettytable

Hey, the exception messages in this prettytable codebase are littered with exclamation marks — stuff like `"Invalid field name: f!"` or `"Field names must be unique!"`. It's confusing because users might think the `"!"` is part of their actual data. For example, someone sees `"Invalid field name: f!"` and wonders whether they accidentally passed `"f!"` instead of `"f"`.

Python's built-in exceptions never use exclamation marks, and neither should we.

Please clean up all exception messages: remove trailing `"!"`, replace mid-sentence `"!"` with `"."`, and make sure everything reads consistently (capitalization, punctuation, etc.).

## What I need

- All exception messages fixed — no exclamation marks
- Existing tests still pass
- CHANGELOG updated to mention this change
- Validation methods should have docstrings and type annotations
- Run `verify_tests.py` to confirm everything passes

Create your own virtual environment, install the package in dev mode, then run the tests.
