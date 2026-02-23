#!/usr/bin/env python
"""
Verification test suite for prettytable exception message cleanup.

Tests validate that:
  1. Exception messages do not contain exclamation marks
  2. Messages use proper sentence formatting and capitalization
  3. CHANGELOG documents the changes
  4. Validation methods have docstrings
  5. Validation methods have type annotations

Run with:
    python -m pytest verify_tests.py -v
Or:
    python verify_tests.py
"""

import ast
import inspect
import os
import re
import sys

import pytest

# ---------------------------------------------------------------------------
# Path setup — resolve the project root so imports work regardless of cwd.
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
PRETTYTABLE_PY = os.path.join(SRC_DIR, "prettytable", "prettytable.py")
CHANGELOG_PATH = os.path.join(BASE_DIR, "CHANGELOG.md")

sys.path.insert(0, SRC_DIR)

from prettytable import PrettyTable, from_html_one  # noqa: E402


# ---------------------------------------------------------------------------
# Helper: recursively extract string-literal fragments from AST nodes.
# ---------------------------------------------------------------------------
def _extract_strings(node):
    """Return a list of plain-string fragments found in *node*."""
    parts = []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        parts.append(node.value)
    elif isinstance(node, ast.JoinedStr):          # f-string
        for v in node.values:
            parts.extend(_extract_strings(v))
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        parts.extend(_extract_strings(node.left))
        parts.extend(_extract_strings(node.right))
    return parts


# ===================================================================
# 1. Static analysis — no "!" inside raise Exception(...)
# ===================================================================
class TestNoExclamationInSource:
    """AST-based scan: raise Exception() calls must not contain '!'."""

    def _find_violations(self):
        with open(PRETTYTABLE_PY, "r", encoding="utf-8") as fh:
            tree = ast.parse(fh.read())

        violations = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            exc = node.exc
            if not isinstance(exc, ast.Call):
                continue
            for arg in exc.args:
                parts = _extract_strings(arg)
                combined = "".join(parts)
                # != is a legitimate "not-equal" notation, not an exclamation
                cleaned = combined.replace("!=", "")
                if "!" in cleaned:
                    violations.append((node.lineno, combined.strip()[:80]))
        return violations

    def test_no_exclamation_marks(self):
        """No exception message should contain an exclamation mark."""
        violations = self._find_violations()
        detail = "\n".join(f"  Line {ln}: {msg}" for ln, msg in violations)
        assert not violations, (
            f"Found {len(violations)} exception message(s) with '!':\n{detail}"
        )


# ===================================================================
# 2. Runtime tests — trigger exceptions and inspect the message
# ===================================================================
class TestRuntimeMessages:
    """Trigger real exceptions and assert no '!' in the message text."""

    @staticmethod
    def _clean(msg):
        """Remove legitimate != so only real '!' are checked."""
        return msg.replace("!=", "")

    # -- field names -------------------------------------------------------
    def test_duplicate_field_names(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t.field_names = ["A", "A"]
        assert "!" not in self._clean(str(ei.value))

    # -- alignment ---------------------------------------------------------
    def test_invalid_align(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_align("x")
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_valign(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_valign("x")
        assert "!" not in self._clean(str(ei.value))

    # -- header style ------------------------------------------------------
    def test_invalid_header_style(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_header_style("bad")
        assert "!" not in self._clean(str(ei.value))

    # -- numeric / boolean validators --------------------------------------
    def test_invalid_nonneg_int(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_nonnegative_int("padding_width", -1)
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_true_or_false(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_true_or_false("border", "maybe")
        assert "!" not in self._clean(str(ei.value))

    # -- format validators -------------------------------------------------
    def test_invalid_int_format(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_int_format("int_format", "abc")
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_float_format(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_float_format("float_format", "abc")
        assert "!" not in self._clean(str(ei.value))

    # -- callable / rules --------------------------------------------------
    def test_invalid_function(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_function("sort_key", "not_a_func")
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_hrules(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_hrules("hrules", 999)
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_vrules(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_vrules("vrules", 999)
        assert "!" not in self._clean(str(ei.value))

    # -- field name / single char / attributes -----------------------------
    def test_invalid_field_name(self):
        t = PrettyTable()
        t.field_names = ["A", "B"]
        with pytest.raises(Exception) as ei:
            t._validate_field_name("sortby", "Z")
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_single_char(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_single_char("junction_char", "xx")
        assert "!" not in self._clean(str(ei.value))

    def test_invalid_attributes(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_attributes("attributes", "bad")
        assert "!" not in self._clean(str(ei.value))

    # -- set_style ---------------------------------------------------------
    def test_invalid_preset_style(self):
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t.set_style(999)
        assert "!" not in self._clean(str(ei.value))

    # -- row / column operations -------------------------------------------
    def test_del_row_out_of_range(self):
        t = PrettyTable()
        t.field_names = ["A"]
        t.add_row([1])
        with pytest.raises(Exception) as ei:
            t.del_row(99)
        assert "!" not in self._clean(str(ei.value))

    def test_add_column_wrong_length(self):
        t = PrettyTable()
        t.field_names = ["A"]
        t.add_row([1])
        t.add_row([2])
        with pytest.raises(Exception) as ei:
            t.add_column("B", [10])
        assert "!" not in self._clean(str(ei.value))

    # -- HTML --------------------------------------------------------------
    def test_from_html_one_multiple_tables(self):
        html = (
            "<table><tr><td>1</td></tr></table>"
            "<table><tr><td>2</td></tr></table>"
        )
        with pytest.raises(Exception) as ei:
            from_html_one(html)
        assert "!" not in self._clean(str(ei.value))


# ===================================================================
# 3. Message capitalization & consistency
# ===================================================================
class TestMessageConsistency:
    """Exception messages should start with uppercase and use '.' (not '!') as
    a sentence separator."""

    def test_no_lowercase_start_in_plain_string_messages(self):
        """Plain-string (non-f-string) exception messages must start with
        an uppercase letter."""
        with open(PRETTYTABLE_PY, "r", encoding="utf-8") as fh:
            tree = ast.parse(fh.read())

        violations = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            exc = node.exc
            if not isinstance(exc, ast.Call) or not exc.args:
                continue
            first_arg = exc.args[0]
            if isinstance(first_arg, ast.Constant) and isinstance(
                first_arg.value, str
            ):
                msg = first_arg.value
                if msg and msg[0].islower():
                    violations.append((node.lineno, msg[:60]))

        detail = "\n".join(f"  Line {ln}: '{m}'" for ln, m in violations)
        assert not violations, (
            f"Found message(s) starting with lowercase:\n{detail}"
        )

    def test_no_exclamation_as_sentence_separator(self):
        """'!' should not be used to separate sentences within a message."""
        t = PrettyTable()
        with pytest.raises(Exception) as ei:
            t._validate_true_or_false("border", "maybe")
        msg = str(ei.value)
        assert "! " not in msg, f"'!' used as sentence separator: {msg}"


# ===================================================================
# 4. CHANGELOG mentions the change
# ===================================================================
class TestChangelog:
    """CHANGELOG.md should document the exception-message cleanup."""

    def test_changelog_mentions_exception_changes(self):
        assert os.path.exists(CHANGELOG_PATH), "CHANGELOG.md not found"
        with open(CHANGELOG_PATH, "r", encoding="utf-8") as fh:
            content = fh.read().lower()

        keywords = ["exclamation", "exception message", "error message"]
        found = any(kw in content for kw in keywords)
        assert found, (
            "CHANGELOG.md should mention the exception message cleanup. "
            "Expected one of: " + ", ".join(keywords)
        )


# ===================================================================
# 5. Docstrings on validation methods
# ===================================================================
VALIDATION_METHODS = [
    "_validate_field_names",
    "_validate_header_style",
    "_validate_align",
    "_validate_valign",
    "_validate_nonnegative_int",
    "_validate_true_or_false",
    "_validate_int_format",
    "_validate_float_format",
    "_validate_function",
    "_validate_hrules",
    "_validate_vrules",
    "_validate_field_name",
    "_validate_all_field_names",
    "_validate_single_char",
    "_validate_attributes",
]


class TestDocstrings:
    """Every validation method should have a docstring."""

    @pytest.mark.parametrize("method_name", VALIDATION_METHODS)
    def test_has_docstring(self, method_name):
        method = getattr(PrettyTable, method_name, None)
        assert method is not None, f"{method_name} not found on PrettyTable"
        doc = inspect.getdoc(method)
        assert doc and doc.strip(), f"{method_name} should have a docstring"


# ===================================================================
# 6. Type annotations on validation methods
# ===================================================================
class TestTypeAnnotations:
    """Validation methods should carry type annotations."""

    @pytest.mark.parametrize("method_name", VALIDATION_METHODS)
    def test_has_type_hints(self, method_name):
        method = getattr(PrettyTable, method_name, None)
        assert method is not None, f"{method_name} not found on PrettyTable"

        sig = inspect.signature(method)
        params = {
            k: v for k, v in sig.parameters.items() if k != "self"
        }
        annotated_params = sum(
            1
            for v in params.values()
            if v.annotation is not inspect.Parameter.empty
        )
        has_return = sig.return_annotation is not inspect.Signature.empty
        assert annotated_params > 0 or has_return, (
            f"{method_name} should have type annotations on parameters or return type"
        )


# ===================================================================
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
