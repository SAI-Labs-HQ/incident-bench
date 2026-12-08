"""One place for prompt files and one template syntax.

    prompts/checks/<name>.md   LLM checks used at run time (src/ib/checks/registry.py declares each one)

Placeholders are `{{name}}`. Everything else is literal text (JSON braces need no escaping). A file's single trailing
newline is not part of the template.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "prompts"
_VAR = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def path(rel: str) -> Path:
    p = PROMPTS / rel
    return p if p.suffix else p.with_suffix(".md")


def load(rel: str) -> str:
    """Template text of prompts/<rel>(.md)."""
    t = path(rel).read_text()
    return t[:-1] if t.endswith("\n") else t


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def variables(template: str) -> set[str]:
    return set(_VAR.findall(template))


def render(template: str, values: dict, strict: bool = True) -> str:
    """Fill {{name}} placeholders. strict: every placeholder must have a value (a missing input is a bug, never an
    empty string sent to a model)."""
    missing = variables(template) - set(values)
    if strict and missing:
        raise KeyError(f"prompt placeholders without a value: {sorted(missing)}")

    def sub(m: re.Match) -> str:
        k = m.group(1)
        return str(values[k]) if k in values else m.group(0)
    return _VAR.sub(sub, template)
