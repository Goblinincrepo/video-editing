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

    def test_card_travel_and_reading_hold(self):
        for fps in (30, 60):
            start = 7*fps
            event = dict(self.events[1], **{"in": start, "hits": [
                [start+6*fps, start+8*fps, 0, 30, 80, 60]]})
            def offset(n, available=50):
                return channel.card_offset(event, n/fps, fps, available, available)
            ys = [offset(n)[1] for n in range(fps, 5*fps)]
            self.assertAlmostEqual(max(ys)-min(ys), 14)
            self.assertLess(max(abs(b-a) for a, b in zip(ys, ys[1:])), 11.1/fps)
            for n in range(6*fps, 8*fps):
                self.assertEqual(offset(n), (0, 0))
            self.assertLessEqual(max(max(map(abs, offset(n, 3))) for n in range(10*fps)), 3+1e-9)

    def test_card_pixels_move_between_integer_positions(self):
        for scale in (1, 1.5):
            for fps in (30, 60):
                positions = []
                for i in range(6):
                    t = 2+i/fps
                    z = Image.new("RGBA", (180, 180))
                    art = Image.new("RGBA", (100, 100))
                    art.paste("white", (30, 30, 70, 70))
                    dx, dy = channel.card_offset(self.events[1], t, fps, 50, 50)
                    channel.moving_panel(z, art, 40, 40, 90, 90, dx*scale, dy*scale, t, scale, 1)
                    positions.append(z.crop((88, 60, 92, 80)).tobytes())
                self.assertEqual(len(set(positions)), 6)

    def test_placement_depends_on_the_shot(self):
        self.events.append(dict(self.events[4], **{"in": 1300, "out": 1540}))
        self.assertTrue(any("default label" in w for w in channel.check_plan(self.p)))
        self.events[-1]["at"] = [700, 240]
        self.assertEqual(channel.check_plan(self.p), [])
        self.events[4]["at"] = [700, 240]
        self.assertEqual(channel.check_plan(self.p), [])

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

    def test_alternative_stays_inside_current_topic(self):
        self.p["beats"][1].update(major=False)
        self.fails("Unexpected chapter transition")
        self.events.pop(3)
        self.assertEqual(channel.check_plan(self.p), [])

    def test_readable_panel_needs_no_duplicate_caption(self):
        beat = self.p["beats"][0]
        beat.update(image_only=True, until=340)
        self.events.append({"kind":"note", "lines":["Rare", "Amulet"], "in":280, "out":340})
        self.fails("Remove redundant note")
        self.events[-1].update(kind="credit", lines=["Guest"])
        self.assertEqual(channel.check_plan(self.p), [])
        beat.update(until=200)
        self.fails("Check end of cue")

    def test_legacy_comparison_warns(self):
        self.events.append({"kind":"compare", "in":1300, "out":1600,
                            "lines":["Extra charges", "VS. Cooldown on hit"]})
        self.assertTrue(any("equal choices" in m for m in channel.check_plan(self.p)))
        self.events[-1].update(kind="choice", lines=["Extra charges", "Cooldown on hit"])
        self.assertEqual(channel.check_plan(self.p), [])

    def test_peers_fit_as_one_group(self):
        for s in (1, 1.5):
            for lines in (("Ice", "Lightning Bolt"), ("Lightning Bolt", "Ice")):
                full = channel.letters("LIGHTNING BOLT", 35, channel.IVORY, 600, s)
                width = int((full.width-2*round(25*s))*.82/s)
                a, b = channel.matched_lines(lines, 35, width, s)
                self.assertEqual(a.height, b.height)
                self.assertLess(a.height, full.height)
                self.assertLessEqual(max(a.width,b.width), round(width*s)+2*round(25*s))

    def test_choice_is_symmetric(self):
        for s in (1, 1.5):
            e = {"kind":"choice", "lines":["First", "Second"], "join":"OR"}
            with patch.object(channel, "place") as place:
                channel.caption(Image.new("RGBA", (round(1280*s), round(720*s))), e, .1, 1, s)
            a, join, b = [call.args for call in place.call_args_list]
            self.assertEqual(a[1].height, b[1].height)
            self.assertLess(join[1].height, a[1].height)
            self.assertEqual(a[4], b[4])
            self.assertAlmostEqual(join[3]-a[3], b[3]-join[3])
            self.assertEqual(a[1].tobytes(), channel.letters("FIRST",35,channel.IVORY,414,s).tobytes())
            self.assertEqual(b[1].tobytes(), channel.letters("SECOND",35,channel.IVORY,414,s).tobytes())

    def test_caption_roles(self):
        z = Image.new("RGBA", (1280,720))
        for kind, lines in [("steps", ["Open", "Select", "Craft"]),
                            ("verdict", ["For speed", "Use a dash"]),
                            ("metric", ["Target", "50%", "Cooldown"]),
                            ("note", ["When empty", "Reset"])]:
            with patch.object(channel, "place") as place:
                channel.caption(z, {"kind":kind, "lines":lines}, 1, 1, 1)
            heights = [call.args[1].height for call in place.call_args_list]
            if kind == "steps":
                self.assertEqual(len(set(heights)), 1)
            else:
                self.assertGreater(heights[1], heights[0])

    def test_bad_choice_copy_and_placement(self):
        with self.assertRaisesRegex(ValueError, "connector"):
            channel.check_text({"kind":"choice", "lines":["A", "VS. B"]})
        with self.assertRaisesRegex(ValueError, "inside the frame"):
            channel.caption(Image.new("RGBA",(1280,720)),
                            {"kind":"choice","at":[10,650],"lines":["First","Second"]},1,1,1)

    def test_legacy_relay_default(self):
        event = self.events[3]
        event.pop("preset")
        self.assertEqual(channel.check_plan(self.p), [])
        for height in (720, 1080):
            item = channel.intro(event, height)
            self.assertEqual((item.id, item.cut, item.length), ("01", 16, 220))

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

    def two_topics(self):
        self.p["transition"] = {"preset": "02", "trigger": "new question"}
        self.p["beats"][1].update(change="new question")
        self.p["beats"][2].update(change="another option")
        self.p["beats"][3].update(change="new question", read=1840)
        self.events[3].pop("preset")
        self.events[3]["out"] = 555
        self.events.append({"kind": "chapter", "in": 1800, "out": 1995,
                            "lines": ["HOW TO", "PLAY"]})
        self.p["cuts"] = [367, 1807]

    def test_video_style_applies_to_render_and_export(self):
        self.two_topics()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            plan = path/"plan.json"
            plan.write_text(json.dumps(self.p), encoding="utf8")
            film = channel.Film(plan, 720)
            self.assertEqual(film.warnings, [])
            self.assertNotIn("preset", self.events[3])
            for n in (400, 1840):
                self.assertIsNotNone(film.frame(n).getbbox())
            with patch.object(film, "inspect"), patch.object(film, "spans", return_value=[]):
                film.export(path/"out")
            result = json.loads((path/"out/placement.json").read_text())
            self.assertEqual(result["cuts"], [367, 1807])
            self.assertEqual(result["audio"], [])

    def test_cannot_switch_style(self):
        self.two_topics()
        self.events[-1]["preset"] = "01"
        self.fails("Mixed chapter styles")

    def test_mixed_event_presets_without_video_rule(self):
        self.events.append({"kind": "chapter", "in":1800, "out":1995,
                            "preset":"02", "lines":["HOW TO","PLAY"]})
        self.fails("Mixed chapter styles")

    def test_same_trigger_requires_same_treatment(self):
        self.two_topics()
        self.events.pop()
        self.fails("Missing visual transition")

    def test_unrelated_change_does_not_earn_a_title(self):
        self.two_topics()
        self.p["beats"][3]["change"] = "another option"
        self.fails("Unexpected chapter transition")

    def test_no_unmapped_title(self):
        self.two_topics()
        del self.p["beats"][3]["change"]
        self.fails("no matching new question cue")

    def test_no_conflicting_classifications(self):
        self.two_topics()
        self.p["beats"][1]["major"] = False
        self.fails("Conflicting transition rule")

    def test_style_and_trigger_are_independent(self):
        self.two_topics()
        self.p["transition"] = {"preset":"05", "trigger":"new build"}
        for index in (1, 3):
            self.p["beats"][index]["change"] = "new build"
        for event in (self.events[3], self.events[-1]):
            event.update(lines=["YOUR","NEXT","BUILD"], out=event["in"]+217)
        self.p["cuts"] = [374, 1814]
        self.assertEqual(channel.check_plan(self.p), [])


class AutomaticEmphasis(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.doc = dict(fps=60, frames=3000, chapters=[[0,"Start"],[900,"Two"],[1800,"Three"]],
                        beats=[{"frame":0, "cue":"opening"}], assets={}, events=[],
                        exceptions={"open":"test","close":"test"}, speech={"words":[]})

    def say(self, text, start=2):
        for i, word in enumerate(text.split()):
            t = start+i*.4
            self.doc["speech"]["words"].append(dict(word=word, start=t, end=t+.22))

    def build(self, height=720):
        path = self.root/"test.json"
        path.write_text(json.dumps(self.doc))
        return channel.Film(path, height)

    def test_spoken_order_matches_pixels(self):
        self.say("I rank them by damage, speed, and survivability.")
        self.doc["accents"] = {"damage":"#ff5353","speed":"#ffce3c","survivability":"#6fe78d"}
        for fps in (30,60):
            self.doc["fps"] = fps
            for h in (720,1080):
                film = self.build(h)
                e, = film.events
                self.assertEqual(e["lines"], ["DAMAGE","SPEED","SURVIVABILITY"])
                self.assertEqual(e["cues"], [round(t*fps) for t in (3.6,4,4.8)])
                layout = channel.emphasis_layout(e, film.s, film.accents)
                self.assertEqual(len({im.height for im, _, _ in layout}), 1)
                self.assertIsNone(film.frame(e["in"]-1).getbbox())
                for i, (im, x, y) in enumerate(layout):
                    def colors(n):
                        z = film.frame(n)
                        return {color for _,color in z.crop((0,int(y-36*film.s),z.width,int(y+36*film.s))).getcolors(1_000_000)}
                    cue = e["cues"][i]
                    color = channel.Image.new("RGBA",(1,1),self.doc["accents"][e["lines"][i].lower()]).getpixel((0,0))
                    if i:
                        self.assertNotIn(color,colors(cue-1))
                    self.assertIn(color,colors(cue+round(.2*fps)))
                    self.assertIn(color,colors(e["out"]-round(.3*fps)))
                self.assertIsNone(film.frame(e["out"]).getbbox())

    def test_unseen_subject_and_repetition(self):
        self.say("We compare lenses on focal length, aperture, and weight.")
        self.say("We compare lenses on focal length, aperture, and weight.", 12)
        film = self.build()
        self.assertEqual([e["lines"] for e in film.events], [["FOCAL LENGTH","APERTURE","WEIGHT"]])
        self.assertIn("repeated",film.decisions[1]["decision"])

    def test_no_extra_overlay(self):
        self.say("Three factors: cost, yield, and risk.")
        self.doc["speech"]["visible"] = [{"in":155,"out":360,"text":"Total COST"}]
        self.assertFalse(self.build().events)
        self.doc["speech"]["visible"] = []
        self.doc["beats"].append({"frame":180,"cue":"cost","image_only":True,"until":245})
        self.assertFalse(self.build().events)
        self.doc["beats"].pop()
        self.doc["events"].append({"in":200,"out":400,"kind":"single","lines":["Existing title"]})
        self.assertEqual(len(self.build().events),1)

    def test_incidental_list_and_unstressed_narration(self):
        self.say("I collected wood, stone and water. The doors are red and blue. Move forward.")
        self.assertFalse(self.build().events)

    def test_protect_negation(self):
        self.say("Never sell this!")
        self.assertEqual(self.build().events[0]["lines"], ["NEVER SELL THIS"])

    def test_bounded_phrase_and_word_onsets(self):
        self.say("You can equip up to three unique charms.")
        for height in (720, 1080):
            film = self.build(height)
            event, = film.events
            self.assertEqual(event["lines"], ["UP TO THREE", "UNIQUE CHARMS"])
            self.assertEqual(event["focus"], [2, None])
            self.assertEqual(event["cues"], [192, 264])
            self.assertIsNone(film.frame(191).getbbox())
            self.assertIsNotNone(film.frame(280).getbbox())
        self.doc["speech"]["visible"] = [dict(text="Equip up to three unique charms", **{"in":200,"out":310})]
        self.assertFalse(self.build().events)

    def test_focus_follows_meaning_without_topic_tags(self):
        self.say("Never sell this!")
        self.say("This doubles your battery life.", 10)
        self.say("I recommend the wider lens.", 19)
        self.say("Allow roughly 3.5 hours.", 26)
        self.say("But we can only craft one.", 35)
        film = self.build()
        selected = [t.split()[i] for e in film.events for t,i in zip(e["lines"],e["focus"])
                    if i is not None]
        self.assertEqual(selected, ["NEVER","DOUBLES","LENS","3.5","ONE"])
        focus = channel.emphasis_module().focus_words
        self.assertEqual(focus(["NO MORE THAN", "12 HOURS"]), [None,0])
        self.assertEqual(focus(["KEEP THE LID", "CLOSED"], stress={(0,2)}), [2,None])
        self.assertEqual(focus(["KEEP THE", "LID CLOSED"], stress={(1,0)}), [None,0])

    def test_each_peer_has_one_accent(self):
        self.say("We compare lenses on focal length, aperture, and weight.")
        film = self.build()
        event, = film.events
        self.assertEqual(event["focus"], [1,0,0])
        for art,_,_ in channel.emphasis_layout(event, film.s, {}):
            self.assertIn((255,206,60,255), {c for _,c in art.getcolors(1000000)})

    def test_color_only_changes_selected_word(self):
        event = dict(lines=["GO GO GO", "NEXT LINE"], focus=[1,None])
        for scale in (1,1.5):
            base = channel.emphasis_layout(dict(event,focus=[None,None]),scale,{})
            colors = channel.emphasis_layout(event,scale,{})
            self.assertEqual(base[1][0].tobytes(), colors[1][0].tobytes())
            for (a,x,y),(b,u,v) in zip(base,colors):
                self.assertEqual((a.size,x,y), (b.size,u,v))
                self.assertEqual(a.getchannel("A").tobytes(), b.getchannel("A").tobytes())
            line = colors[0][0]
            for i in range(3):
                crop = line.crop((i*line.width//3,0,(i+1)*line.width//3,line.height))
                self.assertEqual((255,206,60,255) in {c for _,c in crop.getcolors(1000000)}, i==1)

    def test_explicit_focus_and_existing_plans(self):
        e = {"kind":"emphasis","in":120,"out":390,"lines":["USE THE WIDE LENS"],"cues":[120]}
        self.doc["events"].append(e)
        self.assertEqual(self.build().events[0]["focus"],[3])
        self.doc.pop("speech")
        self.assertNotIn("focus", self.build().events[0])
        e["focus"] = [2]
        self.doc["accents"] = {"wide":"#88ee44"}
        film = self.build()
        self.assertIn((136,238,68,255), {c for _,c in film.frame(150).getcolors(1000000)})
        for invalid in ([True], [4], [-1], [], 1):
            e["focus"] = invalid
            with self.assertRaisesRegex(ValueError, "focus"):
                self.build()

    def test_identify_new_subjects_without_tags(self):
        self.say("The key takeaway is keep the lid closed.")
        self.say("This doubles your battery life.", 12)
        self.say("I recommend the wider lens.", 21)
        self.say("Don't release the brake too soon.", 30)
        self.say("It's not distance, it's time.", 39)
        film = self.build()
        self.assertEqual([d["role"] for d in film.decisions if d["decision"] == "show"],
                         ["takeaway","result","decision","warning","contrast"])
        self.assertEqual([" ".join(e["lines"]) for e in film.events],
                         ["KEEP THE LID CLOSED", "THIS DOUBLES YOUR BATTERY LIFE",
                          "I RECOMMEND THE WIDER LENS", "DON'T RELEASE THE BRAKE TOO SOON",
                          "IT'S NOT DISTANCE IT'S TIME"])

    def test_qualifiers_and_competing_claims(self):
        self.say("Allow roughly 3.5 hours.")
        self.say("But we can only craft one.", 12)
        self.say("But you need both.", 14.5)
        self.say("Leave at least 20% headroom.", 25)
        self.assertEqual([" ".join(e["lines"]) for e in self.build().events],
                         ["ROUGHLY 3.5 HOURS", "WE CAN ONLY CRAFT ONE", "AT LEAST 20% HEADROOM"])

    def test_context_and_incidental_numbers(self):
        self.say("I picked up 3 rings.")
        self.say("Do we need more than two people?", 9)
        self.say("You should wait unless the light changes.", 16)
        self.say("It does not last up to ten days.", 23)
        self.say("It takes about 50% less time, sometimes.", 30)
        self.say("Use the longer route if it rains.", 40)
        film = self.build()
        self.assertFalse(film.events)
        self.assertTrue(any("unless" in d.get("sentence", "") for d in film.decisions))
        self.assertTrue(any("NOT LAST" in d["lines"][0] for d in film.decisions))

    def test_new_name_and_visible_directive(self):
        self.say("We call this thermal throttling.")
        self.say("Use the copper plate.", 11)
        self.doc["speech"]["visible"] = [{"in":600,"out":950,"text":"Copper Plate"}]
        film = self.build()
        self.assertEqual([e["lines"] for e in film.events], [["THERMAL THROTTLING"]])
        self.assertEqual(film.decisions[1]["decision"], "prefer existing evidence")
        self.doc["speech"]["visible"].append({"in":100,"out":500,"busy":True})
        self.assertFalse(self.build().events)

    def test_recurring_subjects_are_review_only(self):
        self.say("Check the heat exchanger.")
        self.say("The heat exchanger feels warm.", 12)
        self.say("This heat exchanger looks old.", 24)
        self.say("Small towns, small towns.", 36)
        film = self.build()
        self.assertFalse(film.events)
        row, = [d for d in film.decisions if d["role"] == "topic"]
        self.assertEqual(row["lines"], ["HEAT EXCHANGER"])
        self.assertEqual(row["features"]["sentences"], 3)
        self.assertIn("review", row["decision"])

    def test_relative_mic_stress(self):
        import wave
        import numpy as np
        self.say("Here is how it works. Incredible!")
        self.assertFalse(self.build().events)
        with wave.open(str(self.root/"mic.wav"),"wb") as w:
            w.setparams((1,2,8000,0,"NONE","NONE"))
            x = np.ones(5*8000,dtype="<i2")*300
            x[4*8000:] = 3000
            w.writeframes(x.tobytes())
        self.doc["speech"]["mic"]="mic.wav"
        self.assertEqual(self.build().events[0]["lines"],["INCREDIBLE"])

    def test_short_window_and_bad_time(self):
        self.say("Cost, yield, risk.",48)
        self.assertFalse(self.build().events)
        self.doc["speech"]["words"].reverse()
        with self.assertRaisesRegex(ValueError, "ordered"):
            self.build()

    def test_editor_handoff_skips_retakes_and_maps_across_picture_cuts(self):
        self.say("Never use this!", 1)
        self.say("We judge by clarity, pace and tone.", 12)
        source = {"source_sha256":"same", "mic_track":1, "words":self.doc["speech"]["words"]}
        (self.root/"speech.json").write_text(json.dumps(source))
        handoff = {"fps":60, "frames":3000, "sources":{"host":"same"}, "cuts":[
            {"audio":"host","timeline_frame":0,"frames":240,"audio_in":10,"track":1},
            {"audio":"host","timeline_frame":240,"frames":2760,"audio_in":14,"track":1}]}
        self.doc["speech"] = {"handoff":"edit.json","transcripts":{"host":"speech.json"}}
        p = self.root/"edit.json"
        p.write_text(json.dumps(handoff))
        film = self.build()
        e, = film.events
        self.assertEqual(e["lines"], ["CLARITY","PACE","TONE"])
        self.assertEqual(e["in"], 192)
        handoff["cuts"][1]["screen_demo"] = True
        p.write_text(json.dumps(handoff))
        self.assertFalse(self.build().events)
        handoff["sources"]["host"] = "different"
        p.write_text(json.dumps(handoff))
        with self.assertRaisesRegex(ValueError, "another recording"):
            self.build()

    def test_pauses_without_commas(self):
        self.say("These priorities are")
        for i, word in enumerate(("reach","cost","reliability")):
            self.say(word, 3.2+.65*i)
        e, = self.build().events
        self.assertEqual(e["lines"], ["REACH","COST","RELIABILITY"])

    def test_bad_emphasis_cues(self):
        self.doc["events"].append(dict(kind="emphasis",lines=["A","B"],cues=[120,120],
                                       **{"in":120,"out":300}))
        with self.assertRaisesRegex(ValueError,"ordered spoken"):
            self.build()


if __name__ == "__main__":
    unittest.main()
