import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def offline_user_guard(monkeypatch):
    """The shared guard's LLM check (ib.simuser.role_check) needs a model; instance unit tests stay offline. This
    stand-in rejects only the assistant-voice drafts these tests use."""
    import ib.simuser as sim

    async def fake_role_check(text, last_assistant="", persona=""):
        return "not the person's own message: offline test double" if text.startswith("How can I help") else None

    monkeypatch.setattr(sim, "role_check", fake_role_check)
