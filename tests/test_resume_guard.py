"""Play efter paus (9 nov 2026): står tiden still, sök om till samma ställe i samma låt.

Kör: cd ~/lms_bridge && /home/bengtw/edgar/venv/bin/python -m unittest discover -s tests -t .

Speakerbox 9 nov: Spotty-strömmen kom aldrig igång efter play, Lyrion sade 'play' och
vakthunden hoppade till nästa låt efter 30 s. Lyrion är låtsad och tråden körs direkt.
"""
import sys, os, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lms_bridge as lb

MAC = "aa:01"


class FakeLMS:
    """Svarar på status med en följd av (mode, time); allt annat sparas."""
    def __init__(self, states):
        self.states = list(states)
        self.sent = []

    def __call__(self, mac, cmd, timeout=3, _raw=False):
        if cmd[0] == "status":
            mode, t = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return {"result": {"mode": mode, "time": t}}
        self.sent.append(cmd)
        return {"result": {}}


class InlineThread:
    def __init__(self, target, daemon=None):
        self.target = target

    def start(self):
        self.target()


class ResumeGuardTest(unittest.TestCase):
    def run_guard(self, states, mac=MAC):
        fake = FakeLMS(states)
        with mock.patch.object(lb, "lms_json_rpc", fake), \
             mock.patch.object(lb.threading, "Thread", InlineThread), \
             mock.patch.object(lb.time, "sleep", lambda s: None):
            lb._resume_guard(mac)
        return fake.sent

    def test_stream_that_starts_is_left_alone(self):
        self.assertEqual(self.run_guard([("play", 114.3), ("play", 120.0)]), [])

    def test_stuck_stream_seeks_to_same_place(self):
        sent = self.run_guard([("play", 114.3), ("play", 114.3), ("play", 118.0)])
        self.assertEqual(sent, [["time", 114.3]])

    def test_gives_up_after_attempts(self):
        sent = self.run_guard([("play", 114.3)])
        self.assertEqual(sent, [["time", 114.3]] * lb._RESUME_ATTEMPTS)

    def test_paused_again_is_users_choice(self):
        self.assertEqual(self.run_guard([("play", 114.3), ("pause", 114.3)]), [])

    def test_c5_has_its_own_guard(self):
        self.assertEqual(self.run_guard([("play", 1.0)], mac=lb.C5_MAC), [])


if __name__ == "__main__":
    unittest.main()
