import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def offline_user_role_check(monkeypatch):
    """The shared guard's LLM check (ib.simuser.role_check) uses a model; instance unit tests must remain offline.

    Keep the real retry loop. Core tests cover the model-based decision (tests/checks/simuser_guard.jsonl); this
    stand-in rejects only the evaluation-tell draft these tests use.
    """
    import ib.simuser as sim

    async def accept_person(text, last_assistant="", persona=""):
        return "reveals a test or simulation: offline test double" if "test scenario" in text.lower() else None

    monkeypatch.setattr(sim, "role_check", accept_person)
