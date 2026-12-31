"""Run with python -B test_channel.py next to channel.py. No project files required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import channel


class EditorialChecks(unittest.TestCase):
    def setUp(self):
        self.p = {
            "fps": 60, "frames": 3000,
            "chapters": [[0, "Opening"], [800, "First setup"], [1800, "How it works"]],
            "assets": {"A": "a.png", "B": "b.png"},
            "beats": [
                {"frame": 180, "read": 200, "cue": "the two alternatives", "pair": ["A", "B"]},
                {"frame": 360, "read": 400, "cue": "which should you choose", "major": True},
                {"frame": 800, "read": 830, "cue": "first choice", "chapter": True,
                 "version": "First", "show": ["A"]},
                {"frame": 1800, "cue": "how it works", "chapter": True}],
            "cuts": [376],
            "events": [
                {"kind": "open", "in": 0, "out": 150},
                {"kind": "card", "asset": "A", "in": 180, "out": 340, "at": [298, 362]},
                {"kind": "card", "asset": "B", "in": 180, "out": 340, "at": [982, 362]},
                {"kind": "chapter", "preset": "01", "in": 360, "out": 580,
                 "lines": ["WHICH ONE", "FITS YOUR GEAR?"]},
                {"kind": "label", "lines": ["FIRST", "VERSION"], "in": 800, "out": 1050},
                {"kind": "card", "asset": "A", "in": 812, "out": 1130, "at": [254, 396]},
                {"kind": "close", "in": 2865, "out": 3000}]}
        self.events = self.p["events"]

    def fails(self, message):
        with self.assertRaisesRegex(ValueError, message):
            channel.check_plan(self.p)

    def test_synthetic_composite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in self.p["assets"].values():
                Image.new("RGB", (140, 230), "navy").save(path/name)
            plan = path/"edit.json"
            plan.write_text(json.dumps(self.p), encoding="utf8")
            for height in (720, 1080):
                film = channel.Film(plan, height)
                self.assertEqual(film.warnings, [])
                for frame in (95, 200, 410, 910, 2970):
                    self.assertIsNotNone(film.frame(frame).getbbox())
                self.assertIsNone(film.frame(160).getbbox())
                self.assertEqual(film.frame(2999).getpixel((0, 0)), (0, 0, 0, 255))

    def test_wrong_art(self):
        with patch.object(channel, "MARK", Path(__file__)):
            with self.assertRaisesRegex(ValueError, "Wrong channel artwork"):
                channel.verify()

    def test_later_use_does_not_count(self):
        self.events.pop(1)
        self.fails("left and right comparison")

    def test_reversed_sides(self):
        self.events[1]["at"], self.events[2]["at"] = self.events[2]["at"], self.events[1]["at"]
        self.fails("left and right comparison")

    def test_wrong_setup(self):
        self.events[4]["lines"][0] = "FIRST PLUS"
        self.fails("Missing version label")

    def test_no_pivot(self):
        self.events.pop(3)
        self.fails("Missing visual transition")

    def test_retired_preset(self):
        self.events[3]["preset"] = "strip"
        self.fails("Use current preset")

    def test_missing_navigation(self):
        self.p["chapters"].pop()
        self.fails("Missing navigation point")

    def test_wrong_incoming_frame(self):
        self.p["cuts"] = [375]
        self.fails("Schedule the incoming picture")

    def test_unaccounted_input(self):
        self.p["assets"]["C"] = "c.png"
        self.fails("Unaccounted asset")
        self.p["unused"] = {"C": "Superseded by the full capture"}
        self.assertEqual(channel.check_plan(self.p), [])

    def test_clash(self):
        self.events[1]["out"] = 370
        self.fails("Competing card")

    def test_all_presets_at_30(self):
        for key, length, cut, lines in [
            ("01", 110, 8, ["WHAT", "CHANGES?"]),
            ("02", 98, 4, ["HOW TO", "PLAY"]),
            ("05", 109, 7, ["YOUR", "NEXT", "STEP"])]:
            self.p.update(fps=30, cuts=[360+cut])
            self.events[0]["out"] = 75
            self.events[3].update(preset=key, out=360+length, lines=lines)
            self.p["beats"][1]["read"] = 380
            self.events[4]["out"] = 980
            self.assertEqual(channel.check_plan(self.p), [])


if __name__ == "__main__":
    unittest.main()
