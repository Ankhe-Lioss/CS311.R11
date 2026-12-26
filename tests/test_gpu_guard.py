import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eval.gpu_guard import Guard  # noqa: E402


class Fake:
    model = "x"

    def __init__(self, *replies):
        self.replies = list(replies)

    def chat(self, system, user, max_tokens=400):
        return ("", {}) if max_tokens == 1 else (self.replies.pop(0), {})


def test_answer_must_appear_twice():
    g = Guard(Fake("đúng", "đúng"), faults=list, pause=0)
    assert g.chat("", "")[0] == "đúng" and g.unequal == 0
    g = Guard(Fake("hỏng 1", "đúng", "hỏng 2", "đúng"), faults=list, pause=0)
    assert g.chat("", "")[0] == "đúng" and g.unequal == 1


def test_answer_made_during_a_driver_fault_does_not_count():
    times = iter([[time.time() + 5], [], []])
    g = Guard(Fake("hỏng", "đúng", "đúng"), faults=lambda: next(times), pause=0)
    assert g.chat("", "")[0] == "đúng" and g.dropped == 1


def test_gives_up_instead_of_recording_garbage():
    with pytest.raises(SystemExit):
        Guard(Fake(*map(str, range(9))), faults=list, pause=0).chat("", "")
