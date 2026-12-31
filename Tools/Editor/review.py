"""Private, approval-aware review worker. See README for the CLI and schema."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
from pathlib import Path
import time
import uuid

import media as m
from edit import Project, check
import quality as q


class Worker(Project):
    def __init__(self, path, fast=False):
        self.fast = fast
        self.index = path.resolve().parent / ".edit" / "fingerprints.json"
        self.memo = m.read(self.index) if fast and self.index.exists() else {}
        super().__init__(path)
        check(self.size == [1920,1080], "Use a 1920x1080 design canvas")
        q.components(self.p)
        self.version.append("consolidated-1")
        if fast:
            m.save(self.index, self.memo)

    def source_digest(self, path):
        stat = path.stat()
        signature = [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
        old = self.memo.get(str(path))
        if old and old[0] == signature:
            return old[1]
        value = m.digest(path)
        self.memo[str(path)] = [signature, value]
        return value

    def part(self, row, size):
        data = copy.deepcopy({k: row[k] for k in
                             ("video","audio","in","audio_in","track","frames","layers")})
        names = [data["video"],data["audio"]]
        for layer in data["layers"]:
            names.append(layer["asset"])
            if size != self.size:
                x,y,w = layer["box"]
                right = round((x+w)*2/3)
                x,y = round(x*2/3), round(y*2/3)
                width = right-x
                v = self.info[layer["asset"]]["video"]
                height = round(width*v["height"]/v["width"]/2)*2
                check(width > 0 and 0 < height <= size[1], "Layer too small or tall for preview")
                layer["box"] = [x,min(y,size[1]-height),width]
        inputs = [data,size,self.fps,[self.ids[n] for n in names]]
        return inputs, lambda out: m.segment(data,self.paths,size,self.fps,out)

    def produce(self, mode, cut=None, jobs=1, approval=None, gpu=False):
        summary = self.handoff()
        rev = summary["revision"]
        check(self.rows and 1 <= jobs <= 3, "Need cuts and 1-3 workers")
        final = mode == "final"
        check(mode in ("quick","full","final","prepare"), "Unknown mode")
        check(not self.fast or mode in ("quick","prepare"), "Full review and final require strict hashes")
        check(not gpu or mode in ("quick","full"), "NVENC only for previews")
        check(bool(cut) == (mode == "quick"), "Specify a cut only for quick review")
        if final:
            check(approval == rev and (self.cache / ("full-"+rev+".json")).exists(),
                  "Supply the explicitly approved full review revision")
            check(not self.p.get("review_only") and all(
                not self.p["assets"][k].get("preview") for k in self.ids),
                "Relink preview assets before final delivery")
        rows = self.rows
        if cut:
            idx = next((i for i,r in enumerate(rows) if r["id"] == cut), None)
            check(idx is not None, "Unknown cut")
            rows = rows[max(0,idx-1):idx+2]
        size = self.size if final else [1280,720]
        frames = sum(r["frames"] for r in rows)
        notes = q.notes(rows,self.fps,self.p.get("wpm"))
        keys, unique = [], {}
        for row in rows:
            spec, build = self.part(row,size)
            key = m.key(spec)
            keys.append(key)
            unique[key] = (spec,build)
        def make(key):
            spec, build = unique[key]
            return self.cached("part",spec,".mkv",build)
        self.built = 0
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            outputs = dict(zip(unique,pool.map(make, unique)))
        parts = [outputs[k] for k in keys]
        report = dict(schema="goblin-review-1", run=uuid.uuid4().hex,
                      title=self.p.get("title",""), revision=rev, mode=mode, size=size,
                      cuts=[r["id"] for r in rows], startFrame=rows[0]["timeline_frame"],
                      fps=self.fps, frames=frames, projectFrames=self.frames,
                      uniqueParts=len(unique), rebuilt=self.built, warnings=notes,
                      feedback=self.p.get("feedback",[]))
        report["sourceCheck"] = "proxy" if self.p.get("review_only") or any(
            a.get("preview") for a in self.p["assets"].values()) else "verify originals manually"
        if report["sourceCheck"] == "proxy":
            notes.append("Proxy timing check only. Relink originals for quality review or delivery.")
        if mode == "prepare":
            return report
        encoder = "h264_nvenc" if gpu else "libx264"
        rate = "17M" if final else "8M"
        def finish(out):
            m.assemble(parts,out,rate,encoder,not final)
            m.verify(out,frames,size,self.fps)
        def encode():
            return self.cached("delivery" if final else "preview",
                               [[x.name for x in parts],encoder,rate],".mp4",finish)
        try:
            result = encode()
        except ValueError:
            if not gpu:
                raise
            notes.append("NVENC failed, used CPU")
            encoder = "libx264"
            result = encode()
        qa = self.cached("scan",[result.name,m.digest(result)],".json",
                         lambda out: m.save(out,q.inspect(result)))
        notes.extend(m.read(qa))
        report.update(output=result.name, encoder=encoder)
        if mode == "full":
            m.save(self.cache / ("full-"+rev+".json"),report)
        return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project",type=Path)
    parser.add_argument("mode",choices=["quick","full","prepare","final"])
    parser.add_argument("--cut")
    parser.add_argument("--approved")
    parser.add_argument("--jobs",type=int,choices=[1,2,3],default=1)
    parser.add_argument("--fast-index",action="store_true")
    parser.add_argument("--allow-nvenc",action="store_true")
    parser.add_argument("--worker",required=True,action="store_true")
    a = parser.parse_args()
    start = time.perf_counter()
    w = Worker(a.project,a.fast_index)
    ready = time.perf_counter()
    report = w.produce(a.mode,a.cut,a.jobs,a.approved,a.allow_nvenc)
    report.update(seconds=round(time.perf_counter()-start,3),
                  inventorySeconds=round(ready-start,3))
    receipt = w.cache / ("review-"+report["run"]+".json")
    m.save(receipt,report)
    print(receipt)
    if "output" in report:
        print(w.cache / report["output"])
    print(report["revision"],report["seconds"],"seconds,",report["rebuilt"],"rebuilt")
    for message in report["warnings"]:
        print(message)


if __name__ == "__main__":
    main()
