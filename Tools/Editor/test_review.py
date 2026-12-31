import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import media as m
import quality as q
from review import Worker


class Review(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(q.hold("one two three four",60),141)
        self.assertEqual(q.hold("WHICH SETUP / FITS YOUR GEAR?",60),168)
        self.assertEqual(q.hold("one",30),45)
        self.assertEqual(q.hold("one",60,technical=True),114)
        self.assertEqual(q.hold("one two three four",60,150),141)
        layer = dict(template="chapter",asset="card",text="one two",start=6,enter=6,exit=6)
        p = dict(cuts=[dict(id="x",frames=120,layers=[layer])])
        q.components(p)
        self.assertEqual(layer["span"],[6,108])
        layer.update(span=[0,30],highlight_of="missing",zoom=1.5,repeats_visible=True)
        row = dict(id="x",layers=[layer],timeline_frame=0)
        self.assertEqual(len(q.notes([row],60)),4)
        layer["enter"] = 45
        with self.assertRaises(ValueError):
            q.components(p)

    def test_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            f = root/"project.json"
            m.ff("-f","lavfi","-i","color=black:s=320x180:r=30:d=2",
                 "-f","lavfi","-i","anullsrc=r=48000:cl=stereo:d=2",
                 "-threads","1","-c:v","libx264","-c:a","aac",root/"source.mp4")
            m.ff("-f","lavfi","-i","color=white:s=80x40","-frames:v","1",root/"card.png")
            rows = [{"id":str(i),"video":"v","audio":"v","in":i/2,"frames":15}
                    for i in range(4)]
            p = dict(fps=30,assets=dict(v=dict(path="source.mp4"),c=dict(path="card.png")),cuts=rows)
            m.save(f,p)
            a = Worker(f).produce("full",jobs=2)
            self.assertEqual(a["rebuilt"],4)
            self.assertTrue(any("black_start" in x for x in a["warnings"]))
            self.assertTrue(any("silence_start" in x for x in a["warnings"]))
            self.assertEqual(Worker(f).produce("full")["rebuilt"],0)
            rows[1]["layers"]=[dict(asset="c",span=[0,15],box=[0,0,480],enter=4,exit=4)]
            m.save(f,p)
            w = Worker(f,True)
            b = w.produce("quick","1")
            self.assertEqual((b["cuts"],b["rebuilt"]),(["0","1","2"],1))
            pixels = m.ff("-i",w.cache/b["output"],"-vf","crop=16:16:10:10,format=gray",
                          "-f","rawvideo","-")
            levels = [pixels[i*256] for i in (15,17,22,29,30)]
            self.assertTrue(levels[0]<levels[1]<levels[2] and levels[2]>levels[3]>levels[4],levels)
            with self.assertRaises(ValueError):
                Worker(f).produce("final",approval=a["revision"])
            with patch.object(m,"assemble",side_effect=[ValueError("No GPU"),ValueError("CPU")]):
                with self.assertRaisesRegex(ValueError,"CPU"):
                    Worker(f).produce("full",gpu=True)
            result = Worker(f).produce("full")
            self.assertEqual(result["size"],[1280,720])
            final = Worker(f).produce("final",approval=result["revision"])
            self.assertEqual(final["size"],[1920,1080])
            self.assertEqual(final["rebuilt"],4)
            p["review_only"]=True
            m.save(f,p)
            review = Worker(f).produce("full")
            with self.assertRaisesRegex(ValueError,"Relink"):
                Worker(f).produce("final",approval=review["revision"])


if __name__ == "__main__":
    unittest.main()
