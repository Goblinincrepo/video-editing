"""Private project CLI. Run from any directory with a path to project.json."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile

import media as m


def check(ok, why):
    if not ok:
        raise ValueError(why)


def number(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def words(data, duration):
    last = 0
    for w in data["words"]:
        a, b = w["start"], w["end"]
        check(number(a) and number(b) and last <= a <= b <= duration + .05
              and w["word"].strip(), "Invalid word timing or text")
        last = a
    check(data["words"], "Empty transcript")
    return data["words"]


class Project:
    def source_digest(self, path):
        return m.digest(path)

    def __init__(self, file, only=None):
        self.p = p = m.read(file)
        self.root = file.resolve().parent
        self.cache = self.root / ".edit"
        self.cache.mkdir(exist_ok=True)
        self.paths, self.ids, self.info = {}, {}, {}
        self.version = [m.VERSION, m.run(["ffmpeg", "-version"]).splitlines()[0].decode()]
        self.built = 0
        for name, asset in p["assets"].items():
            if only is not None and name != only:
                continue
            path = (self.root / asset["path"]).resolve(strict=True)
            check(self.cache not in path.parents, "Generated files cannot be masters")
            self.paths[name] = path
            self.ids[name] = self.source_digest(path)
            metadata = self.cached("probe", self.ids[name], ".json",
                                   lambda out: m.save(out, m.probe(path)))
            self.info[name] = m.read(metadata)
        self.fps = p.get("fps", 60)
        self.size = p.get("size", [1920, 1080])
        check(self.fps in (30, 60) and len(self.size) == 2 and
              all(type(x) is int and x > 0 and x % 2 == 0 for x in self.size), "Bad output format")
        self.refs = {k for k in self.paths if p["assets"][k].get("role") == "narration_reference"}
        self.hidden = {self.ids[k] for k in self.refs}
        for k in self.refs:
            asset = p["assets"][k]
            tracks = self.info[k]["tracks"]
            track = asset.get("mic_track", 0 if len(tracks) == 1 else None)
            check(type(track) is int and 0 <= track < len(tracks), f"Select mic_track for {k}")
            self.info[k]["audio"] = tracks[track]
            self.info[k]["track"] = track
        self.used = {}
        self.rows = []
        self.frames = 0
        self.built = 0

    def cached(self, task, inputs, ext, build):
        path = self.cache / (task + "-" + m.key([self.version, inputs]) + ext)
        stamp = path.with_suffix(".sha256")
        if path.exists() and stamp.exists() and stamp.read_text() == m.digest(path):
            return path
        with tempfile.TemporaryDirectory(dir=self.cache) as d:
            tmp = Path(d) / path.name
            build(tmp)
            os.replace(tmp, path)
            stamp.write_text(m.digest(path))
        self.built += 1
        return path

    def prepare(self, name, action, model=None):
        path, info = self.paths[name], self.info[name]
        identity = self.ids[name]
        if name in self.refs and action in ("speech", "words", "pauses"):
            track = info["track"]
            identity = [identity, track]
            if model or action == "pauses":
                original = path
                path = self.cached("mic", identity, ".wav", lambda out:
                    m.ff(*m.source(original), "-map", f"0:a:{track}", "-c:a", "pcm_s24le", "-rf64", "auto", out))
        if action == "pauses":
            return self.cached(action, identity, ".json", lambda out: m.pauses(path, out))
        if action == "proxy":
            return self.cached(action, identity, ".mp4", lambda out: m.proxy(path, out))
        if action == "index":
            return self.cached(action, identity, ".json", lambda out: m.analyze(path, info, out))
        if model:
            check(model.is_dir(), "Use an installed local model folder on the worker")
            fingerprint = [(str(f.relative_to(model)), m.digest(f))
                           for f in sorted(model.rglob("*")) if f.is_file()]
            if m.studio_speech(model):
                fingerprint.append(("studio-cli-v1", m.key(os.getenv("EDIT_VOCABULARY", "").strip())))
            def build(out):
                m.transcribe(path, model, out)
                data = m.read(out)
                words(data, info["duration"])
                if name in self.refs:
                    data.update(source_sha256=self.ids[name], mic_track=track)
                    m.save(out, data)
            return self.cached("speech", [identity, fingerprint], ".json", build)
        data = m.read(self.root / self.p["assets"][name]["transcript"])
        check(data["source_sha256"] == self.ids[name] and (name not in self.refs or data.get("mic_track") == track), "Transcript belongs to another recording")
        words(data, info["duration"])
        return self.cached("import", [identity, data], ".json", lambda out: m.save(out, data))

    def span(self, name, stream, start, length):
        info = self.info[name]
        track = info[stream]
        check(track and number(start) and start + length <=
              float(track.get("duration", info["duration"])) + .001,
              f"Missing {stream} or out of range in {name}")

    def plan(self):
        self.used, self.rows, self.frames = {}, [], 0
        seen = set()
        for raw in self.p["cuts"]:
            row = dict(raw)
            tag, n, video = row["id"], row["frames"], row["video"]
            check(tag and tag not in seen and type(n) is int and n > 0, "Invalid ID or frames")
            seen.add(tag)
            length = n / self.fps
            audio = row["audio"]
            demo = row.get("screen_demo") is True
            if demo:
                check(video == audio and audio in self.refs and not row.get("sponsor")
                      and row.get("audio_in") == row["in"],
                      "A demonstration must use the same synced section recording")
                allowed = self.p["assets"][audio].get("reviewed_screen_ranges", [])
                check(any(number(a) and number(b) and a <= row["in"]
                          and row["in"] + length <= b + 1e-8 for a,b in allowed),
                      "Review the exact demonstration range for privacy first")
            else:
                check(self.ids[video] not in self.hidden, "Reference screen cannot be background")
            row["track"] = self.info[audio].get("track", 0)
            if self.refs and not row.get("sponsor"):
                check(demo or (audio in self.refs and self.p["assets"][video].get("role") == "gameplay"),
                      "Use separate gameplay and narration_reference audio")
                check(number(row.get("audio_in")), "Specify narration audio_in independently")
                asset = self.p["assets"][audio]
                check(asset.get("reviewed_sha256") == self.ids[audio]
                      and asset.get("reviewed_track") == row["track"]
                      and isinstance(asset.get("exclude"), list), "Review mic, notes and retakes first")
                for start, end in asset["exclude"]:
                    check(number(start) and number(end) and start < end, "Invalid excluded range")
                    check(row["audio_in"] + length <= start + 1e-8 or row["audio_in"] >= end,
                          f"Cut {tag} includes an editing note or rejected take")
            row.setdefault("audio_in", row["in"])
            self.span(video, "video", row["in"], length)
            self.span(row["audio"], "audio", row["audio_in"], length)
            check(self.p["assets"][row["audio"]].get("role") != "gameplay", "Gameplay audio")
            if self.p["assets"][video].get("role") == "sponsor":
                check(row.get("sponsor"), "Missing sponsor flag")
            if row.get("sponsor"):
                check(row["audio"] == video and row["in"] == row["audio_in"]
                      and not row.get("layers"), "Sponsor must preserve original audio and picture")
            elif self.p["assets"][video].get("role") == "gameplay":
                check(self.ids[video] != self.ids[row["audio"]], "Mute source gameplay")
                check(self.p["assets"][video].get("creator"), "Missing creator")
            ranges = self.used.setdefault(self.ids[video], [])
            a, b = row["in"], row["in"] + length
            check(row.get("reuse_reason") or all(b <= x or a >= y for x, y in ranges),
                  f"Overlapping footage in {tag} needs reuse_reason")
            ranges.append((a, b))
            layers = []
            for item in row.get("layers", []):
                layer = {**self.p.get("templates", {})[item["template"]], **item} if "template" in item else item
                name = layer["asset"]
                check(self.ids[name] not in self.hidden, "Reference screen cannot be a layer")
                asset = self.p["assets"][name]
                if asset.get("role") == "tooltip":
                    check(asset.get("verified") is True and asset.get("patch")
                          and asset["patch"] == self.p.get("patch")
                          and asset.get("source") and asset.get("approved_sha256") == self.ids[name],
                          "Unverified, changed or outdated tooltip")
                start, end = layer["span"]
                x, y, width = layer["box"]
                check(all(type(i) is int for i in (start, end, x, y, width))
                      and 0 <= start < end <= n and min(x, y) >= 0 and width > 0,
                      "Invalid layer timing or position")
                v = self.info[name]["video"]
                check(x+width <= self.size[0] and y+round(width*v["height"]/v["width"]/2)*2
                      <= self.size[1], "Layer outside frame")
                if self.paths[name].suffix.lower() != ".png":
                    self.span(name, "video", layer.get("in", 0), (end-start)/self.fps)
                else:
                    check(layer.get("in", 0) == 0, "Still image must start at zero")
                layers.append(layer)
            row["layers"] = layers
            row["timeline_frame"] = self.frames
            self.frames += n
            self.rows.append(row)
        return self.rows

    def candidates(self, name):
        self.plan()
        ranges = self.used.get(self.ids[name], [])
        items = m.read(self.prepare(name, "index"))
        return sorted([w for w in items if all(w["end"] <= a or w["start"] >= b
                       for a,b in ranges)], key=lambda w: -w["motion"])[:5]

    def handoff(self):
        rows = self.plan()
        revision = m.key([self.p, self.ids, self.version])
        chapters = [{"frame": r["timeline_frame"], "seconds": r["timeline_frame"]/self.fps,
                     "title": r["chapter"]} for r in rows if r.get("chapter")]
        summary = dict(revision=revision, fps=self.fps, frames=self.frames,
                       sources=self.ids, chapters=chapters,
                       status=self.p.get("status", {}), guide=self.p.get("guide_commit"),
                       cuts=[{k:r[k] for k in ("id","timeline_frame","video","in","frames","cue","audio","audio_in","track","reference_at","direction","screen_demo")
                              if k in r} for r in rows])
        m.save(self.cache / ("handoff-"+revision+".json"), summary)
        m.save(self.cache / "latest.json", summary)
        m.save(self.cache / ("project-"+revision+".json"), self.p)
        return summary

    def render(self):
        check(not self.p.get("review_only") and not any(
            a.get("preview") for a in self.p["assets"].values()),
            "Relink preview assets before final delivery")
        self.handoff()
        check(self.rows, "No approved cuts")
        parts = []
        for row in self.rows:
            names = [row["video"], row["audio"]] + [l["asset"] for l in row["layers"]]
            spec = {k: row[k] for k in ("video","audio","in","audio_in","track","frames","layers")}
            inputs = [spec, self.size, self.fps, [self.ids[n] for n in names]]
            parts.append(self.cached("part", inputs, ".mkv",
                lambda out: m.segment(spec, self.paths, self.size, self.fps, out)))
        def finish(out):
            m.assemble(parts, out, "17M")
            m.verify(out, self.frames, self.size, self.fps)
        master = self.cached("master", [p.name for p in parts], ".mp4", finish)
        record = m.read(self.cache / "latest.json")
        record["master"] = master.name
        m.save(self.cache / ("render-"+record["revision"]+".json"), record)
        return master


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("action", choices=["status","pauses","proxy","index","speech","find","render","words"])
    parser.add_argument("asset", nargs="?")
    parser.add_argument("--model", type=Path)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--worker", action="store_true", help="Explicitly allow CPU processing")
    args = parser.parse_args()
    if args.action not in ("status", "words") and not args.worker:
        parser.error("Use --worker on an approved processing machine")
    single = args.action in ("words","speech","index","proxy","pauses")
    if (single or args.action == "find") and not args.asset:
        parser.error("Specify the asset ID")
    p = Project(args.file, args.asset if single else None)
    if args.action == "status":
        data = p.handoff()
        print(json.dumps({k:v for k,v in data.items() if k not in ("sources","cuts","chapters")}))
    elif args.action == "render":
        print(p.render(), "new outputs", p.built)
    elif args.action == "find":
        print(json.dumps(p.candidates(args.asset)))
    elif args.action == "words":
        check(not args.model or args.worker, "Model requires --worker")
        items = m.read(p.prepare(args.asset, "speech", args.model))["words"]
        print(json.dumps([w for w in items if args.start <= w["start"] < args.start+20][:100]))
    else:
        print(p.prepare(args.asset, args.action, args.model))


if __name__ == "__main__":
    main()
