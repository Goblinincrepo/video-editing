import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from edit import Project, words
import media as m


class Editing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = d = Path(cls.tmp.name)
        for name, pattern, hz, fps in [("game","testsrc2",220,60),("host","color=blue",440,30),
                                       ("ad","color=yellow",880,30)]:
            pattern += ":" if "=" in pattern else "="
            m.ff("-f","lavfi","-i",pattern+f"s=160x90:r={fps}:d=3",
                 "-f","lavfi","-i",f"sine=f={hz}:d=3","-threads","1",
                 "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",d/(name+".mp4"))
        m.ff("-f","lavfi","-i","color=red:s=40x20","-frames:v","1",d/"card.png")
        cls.data = dict(size=[160,90], assets={
            "game":dict(path="game.mp4",role="gameplay",creator="Example"),
            "host":dict(path="host.mp4",transcript="words.json"),
            "card":dict(path="card.png"),"ad":dict(path="ad.mp4")},
            templates={"cam":dict(box=[0,66,40])},
            cuts=[dict(id="a",video="game",audio="host",frames=60,chapter="Intro",
                       layers=[dict(template="cam",asset="host",span=[0,60]),
                               dict(asset="card",box=[100,0,40],span=[15,45])]),
                  dict(id="b",video="ad",audio="ad",frames=60,sponsor=True,chapter="Ad")])
        for row in cls.data["cuts"]:
            row["in"] = 0

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.data = copy.deepcopy(type(self).data)
        self.file = self.root/"project.json"

    def project(self):
        m.save(self.file,self.data)
        return Project(self.file)

    def test_render_revision(self):
        p = self.project()
        out = p.render()
        self.assertEqual(p.built,3)
        p.render()
        self.assertEqual(p.built,3)
        def pixel(t,x,y):
            return m.ff(*m.source(out,t),"-frames:v","1","-vf",f"format=rgb24,crop=1:1:{x}:{y}",
                        "-f","rawvideo","-")
        self.assertGreater(pixel(.5,110,10)[0],210)
        self.assertGreater(pixel(.5,15,75)[2],180)
        self.assertGreater(pixel(1.5,15,75)[1],180)
        import array
        for t,hz in [(.1,440),(1.1,880)]:
            samples = array.array("h",m.ff(*m.source(out,t),"-t","0.5","-ac","1","-f","s16le","-"))
            self.assertAlmostEqual(sum(x<0<=y for x,y in zip(samples,samples[1:]))*2,hz,delta=6)
        self.data["cuts"][0]["frames"] = 48
        self.data["cuts"][0]["layers"][0]["span"][1] = 48
        p = self.project()
        self.assertNotEqual(out,p.render())
        self.assertEqual(p.built,2)
        self.assertEqual(p.handoff()["chapters"][1]["seconds"],.8)

    def test_invalid(self):
        for changes in [{"audio":"game"},{"frames":999},{"in":-1},{"id":"b"},
                        {"layers":[dict(asset="card",span=[0,61],box=[0,0,64])]},
                        {"layers":[dict(asset="card",span=[0,1],box=[159,0,64])]}]:
            old = self.data["cuts"][0]
            self.data["cuts"][0] = dict(old,**changes)
            with self.assertRaises(ValueError):
                self.project().plan()
            self.data["cuts"][0] = old
        self.data["cuts"][1]["audio"]="host"
        with self.assertRaises(ValueError):
            self.project().plan()

    def test_overlap(self):
        self.data["cuts"].append(dict(self.data["cuts"][0],id="other"))
        with self.assertRaises(ValueError):
            self.project().plan()
        self.data["cuts"][-1]["reuse_reason"]="comparison"
        self.project().plan()

    def test_cache(self):
        p = self.project()
        path = p.prepare("game","index")
        self.assertTrue(m.read(path)[0]["motion"]>0)
        self.assertEqual(p.candidates("game"),[])
        path.write_text("bad")
        self.assertEqual(path,p.prepare("game","index"))
        self.assertEqual(p.built,2)
        self.assertEqual(m.probe(p.prepare("host","proxy"))["video"]["width"],160)
        self.data["assets"]["game"]["path"]="ad.mp4"
        self.assertNotEqual(path,self.project().prepare("game","index"))

    def test_words(self):
        p = self.project()
        data = dict(words=[dict(word="hello",start=0,end=.5)],source_sha256=p.ids["host"])
        m.save(self.root/"words.json", data)
        self.assertEqual(m.read(p.prepare("host","speech")),data)
        data["source_sha256"]="wrong"
        m.save(self.root/"words.json",data)
        with self.assertRaises(ValueError):
            p.prepare("host","speech")
        with self.assertRaises(ValueError):
            words(data,.1)
        model = self.root/"model"
        model.mkdir(exist_ok=True)
        with patch("media.transcribe",side_effect=lambda a,b,c:m.save(c,data)) as mock:
            p.prepare("host","speech",model)
            p.prepare("host","speech",model)
            self.assertEqual(mock.call_count,1)

    def test_pauses(self):
        m.ff("-f","lavfi","-i","anullsrc=r=48000:cl=stereo:d=1",self.root/"quiet.wav")
        self.data["assets"]["quiet"] = dict(path="quiet.wav")
        self.assertEqual(m.read(self.project().prepare("quiet","pauses")),[dict(start=0,end=1)])

    def test_hd(self):
        self.data.pop("size")
        self.data["cuts"] = [dict(id="short",video="game",audio="host",frames=12,
                                  audio_in=.25,**{"in":.5})]
        p = self.project()
        m.verify(p.render(),12,[1920,1080],60)

    def test_fractional_join(self):
        self.data["cuts"][0].update(frames=37,layers=[])
        self.data["cuts"][1]["frames"]=41
        p = self.project()
        m.verify(p.render(),78,p.size,60)

    def test_cli(self):
        self.project()
        cmd = [sys.executable,Path(__file__).with_name("edit.py"),self.file]
        self.assertIn(b"revision",m.run(cmd+["status"]))
        self.assertEqual(m.run(cmd+["find","game","--worker"]).strip(),b"[]")

    def test_tooltip(self):
        self.data["patch"]="example"
        card = self.data["assets"]["card"]
        card.update(role="tooltip",source="fixture",patch="old",verified=True,
                    approved_sha256=m.digest(self.root/"card.png"))
        with self.assertRaises(ValueError):
            self.project().plan()
        card["patch"]="example"
        self.project().plan()
        card["approved_sha256"]="changed"
        with self.assertRaises(ValueError):
            self.project().plan()

    def test_isolated_query(self):
        self.data["assets"]["ad"]["path"]="absent.mp4"
        m.save(self.file,self.data)
        self.assertEqual(list(Project(self.file,"host").paths),["host"])

    @unittest.skipUnless(os.getenv("EDIT_MODEL") and os.getenv("EDIT_SPEECH"),
                         "needs installed model and a known speech recording")
    def test_real_model(self):
        audio = Path(os.environ["EDIT_SPEECH"]).resolve()
        self.data["assets"]["voice"]=dict(path=str(audio))
        p=self.project()
        result=m.read(p.prepare("voice","speech",Path(os.environ["EDIT_MODEL"])))
        self.assertEqual(result["source_sha256"],p.ids["voice"])
        self.assertTrue(result["words"])

    def test_studio_words(self):
        def token(text, a, b):
            return dict(text=text, offsets={"from":a, "to":b})
        data = dict(transcription=[dict(tokens=[token("[_BEG_]",0,0),
            token(" We're",30,160),token(" build",180,270),token("ing",270,360),
            token(".",360,380),token("[_TT_19]",380,380)])])
        items = list(m.studio_words(data))
        self.assertEqual(items, [dict(word="We're", start=.03, end=.16),
                                 dict(word="building.", start=.18, end=.38)])
        data["transcription"][0]["tokens"][1]["offsets"]["from"] = -1
        with self.assertRaises(ValueError):
            list(m.studio_words(data))

    def test_example(self):
        self.data=m.read(Path(__file__).with_name("example.json"))
        p=self.project()
        m.verify(p.render(),240,p.size,60)

    def test_reference(self):
        import array
        path = self.root/"obs.mkv"
        m.ff(*m.source(self.root/"host.mp4"), *m.source(self.root/"ad.mp4"),
             "-map","0:v","-map","0:a","-map","1:a","-c","copy",path)
        voice=dict(path="obs.mkv",role="narration_reference")
        self.data["assets"]["obs"]=voice
        first=dict(id="one",video="game",audio="obs",audio_in=0,frames=30,**{"in":1})
        second=dict(first,id="two",audio_in=1.5,**{"in":0})
        self.data["cuts"]=[first,second]
        with self.assertRaisesRegex(ValueError,"mic_track"):
            self.project()
        voice.update(mic_track=1,reviewed_track=1,reviewed_sha256=m.digest(path),exclude=[[.5,1.5]])
        p=self.project()
        p.prepare("obs","pauses")
        out=p.render()
        for t in (.05,.55):
            samples=array.array("h",m.ff(*m.source(out,t),"-t","0.4","-ac","1","-f","s16le","-"))
            self.assertAlmostEqual(sum(a<0<=b for a,b in zip(samples,samples[1:]))/.4,880,delta=6)
        self.assertEqual(p.handoff()["cuts"][1]["audio_in"],1.5)
        self.data["assets"]["alias"]=dict(path="obs.mkv")
        for changes in [dict(video="obs"),dict(audio_in=.25),dict(audio="host"),
                        dict(layers=[dict(asset="alias",span=[0,30],box=[0,0,30])])]:
            self.data["cuts"]=[dict(first,**changes)]
            with self.assertRaises(ValueError):
                self.project().plan()
        self.data["cuts"]=[first]
        demo = dict(first,video="obs",screen_demo=True,**{"in":0})
        self.data["cuts"]=[demo]
        with self.assertRaisesRegex(ValueError,"privacy"):
            self.project().plan()
        voice["reviewed_screen_ranges"]=[[0,.5]]
        self.assertEqual(self.project().plan()[0]["track"],1)
        for changes in [dict(audio_in=.1),dict(frames=31),dict(sponsor=True),dict(video="alias")]:
            self.data["cuts"]=[dict(demo,**changes)]
            with self.assertRaises(ValueError):
                self.project().plan()
        self.data["cuts"]=[first]
        voice["mic_track"]=0
        with self.assertRaisesRegex(ValueError,"Review mic"):
            self.project().plan()

    def test_worker_gate(self):
        r=subprocess.run([sys.executable,Path(__file__).with_name("edit.py"),self.file,"render"],
                         capture_output=True)
        self.assertIn(b"--worker",r.stderr)


if __name__ == "__main__":
    unittest.main()
