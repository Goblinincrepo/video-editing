"""Local, deterministic emphasis pass over retained narration in output seconds."""
import json
import math
import re
import wave
from collections import Counter

import numpy as np


def norm(text):
    return " ".join(re.findall(r"[\w%+]+", text.casefold()))


def retained(speech, root, fps, total):
    """Map source words to output time using the editor's verified handoff."""
    if "handoff" not in speech:
        return speech["words"], []
    if "words" in speech:
        raise ValueError("Choose either a handoff or aligned words")
    data = json.loads((root/speech["handoff"]).read_text(encoding="utf-8-sig"))
    if (data["fps"], data["frames"]) != (fps, total):
        raise ValueError("Handoff timing does not match this plan")
    tracks, words, blocked = {}, [], []
    cursor, previous = 0, None
    for cut in data["cuts"]:
        start, duration = cut["timeline_frame"], cut["frames"]
        if start != cursor or duration <= 0:
            raise ValueError("Handoff has a gap or overlapping cuts")
        cursor += duration
        name = cut["audio"]
        if cut.get("screen_demo") or name not in speech["transcripts"]:
            blocked.append((start, cursor))
            previous = None
            continue
        if name not in tracks:
            tracks[name] = json.loads((root/speech["transcripts"][name]).read_text(encoding="utf-8-sig"))
        track = tracks[name]
        if (track.get("source_sha256") != data["sources"][name]
                or track.get("mic_track") != cut["track"]):
            raise ValueError("Transcript belongs to another recording or mic")
        a = cut["audio_in"]
        b = a+duration/fps
        split = previous is None or previous[0] != name or abs(previous[1]-a) > .0001
        for w in track["words"]:
            if a <= (w["start"]+w["end"])/2 < b:
                words.append(dict(w, start=start/fps+max(0, w["start"]-a),
                                  end=start/fps+min(b, w["end"])-a, split=split))
                split = False
        previous = (name, b) if not split else None
    if cursor != total:
        raise ValueError("Handoff ends before or after the planned timeline")
    return words, blocked


def measure(words, path):
    """Estimate relative loudness on the aligned mic, never on mixed gameplay."""
    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2:
            raise ValueError("Use a 16-bit PCM mic WAV on the edited timeline")
        rate = audio.getframerate()
        levels = []
        for w in words:
            a, b = round(w["start"]*rate), round(w["end"]*rate)
            if b > audio.getnframes() or b <= a:
                raise ValueError("Mic and speech timestamps disagree")
            audio.setpos(a)
            samples = np.frombuffer(audio.readframes(b-a), dtype="<i2").astype(float)
            levels.append(10*math.log10(1+np.mean(samples**2)))
    for i, w in enumerate(words):
        nearby = levels[max(0, i-10):i+11]
        if len(nearby) >= 5 and levels[i] > 35 and levels[i] >= np.median(nearby)+5:
            w["stress"] = True


def sentences(words):
    current = []
    for w in words:
        if current and (w.get("split") or w["start"]-current[-1]["end"] > 1.2 or
                        re.search(r'[.!?][”"]?$', current[-1]["word"])):
            yield current
            current = []
        current.append(w)
    if current:
        yield current


def terms(ws):
    """Find short parallel units, preserving the first spoken frame of each."""
    parts = [[]]
    for i, w in enumerate(ws):
        prev = ws[i-1]
        if i and (prev["word"].endswith((",", ";")) or w["start"]-prev["end"] >= .30
                  or norm(w["word"]) in ("and", "or")) and parts[-1]:
            parts.append([])
        if not parts[-1] and norm(w["word"]) in ("and", "or"):
            continue
        parts[-1].append(w)
    if len(parts) not in (2, 3) or not all(1 <= len(p) <= 3 for p in parts):
        return []
    lengths = [len(p) for p in parts]
    if max(lengths)-min(lengths) > 1:
        return []
    return parts


def proposal(ws, recurrence):
    plain = [norm(w["word"]) for w in ws]
    full = " ".join(plain)
    # Structural signals concern the *relationship* between phrases.
    boundary = 0
    framing = re.search(r"\b(?:rank\w*|criteria|judg\w*|compar\w*|evaluat\w*|priorit\w*|"
                        r"factors?|principles?|pillars?|requirements?|reasons?|rules?|"
                        r"key|important|matters?|depend\w*|decid\w*|measur\w*)\b", full)
    for i, w in enumerate(ws[:-1]):
        if (w["word"].endswith(":") or plain[i] in ("are", "include", "by") or
                (framing and plain[i] in ("on", "for", "at", "using")) or
                " ".join(plain[max(0,i-1):i+1]) in ("based on", "look at", "focus on",
                                                    "comes to", "depends on", "down to")):
            boundary = i+1
    parts = terms(ws[boundary:])
    if (not parts and framing and boundary and len(ws)-boundary == 3
            and all(w.get("stress") for w in ws[boundary:])):
        parts = [[w] for w in ws[boundary:]]
    if parts:
        names = [norm(" ".join(w["word"] for w in p)) for p in parts]
        if len(set(names)) == len(names) and all(names):
            score = {"parallel": 2}
            if boundary and (framing or ws[boundary-1]["word"].endswith(":")):
                score["introduced group"] = 3
            elif not boundary and len(parts) == 3 and all(len(p) == 1 for p in parts):
                score["standalone list"] = 3
            if sum(recurrence[n] > 1 for n in names) >= 2:
                score["recurring ideas"] = 2
            if sum(any(w.get("stress") for w in p) for p in parts) >= 2:
                score["spoken stress"] = 2
            return "structure", parts, score
    # Keep short complete statements intact, including any negation or qualifier.
    if 1 <= len(ws) <= 5 and len(full) <= 26:
        score = {}
        if any(t in ("never", "avoid", "stop", "don't", "dont", "must") for t in plain):
            score["warning"] = 3
        if ws[-1]["word"].endswith("!"):
            score["emphatic punctuation"] = 2
        if any(w.get("stress") for w in ws):
            score["spoken stress"] = 3
        if len(ws) <= 3 and score:
            score["short delivery"] = 1
        if score:
            return "stress", [ws], score
    return None


def plan(doc, root):
    """Return additional overlay events and a private audit trail, without mutating input."""
    speech = doc.get("speech")
    if not speech:
        return [], []
    fps, total = doc["fps"], doc["frames"]
    source, blocked = retained(speech, root, fps, total)
    words = [dict(w, word=w["word"].strip()) for w in source]
    previous = 0
    for w in words:
        if not (previous <= w["start"] < w["end"] <= total/fps+.001) or not w["word"]:
            raise ValueError("Use ordered, nonempty words in edited timeline seconds")
        previous = w["start"]
    if words and speech.get("mic"):
        measure(words, root/speech["mic"])
    groups = list(sentences(words))
    recurrence = Counter(t for ws in groups for t in {norm(w["word"]) for w in ws})
    blocked.extend((e["in"],e["out"]) for e in doc["events"] if e["kind"] != "credit")
    for beat in doc.get("beats", []):
        if beat.get("image_only"):
            blocked.append((beat["frame"], beat.get("until",beat.get("read",beat["frame"])+1)))
    audit, candidates = [], []
    for ws in groups:
        result = proposal(ws, recurrence)
        if result is None:
            continue
        role, parts, features = result
        lines = [" ".join(w["word"] for w in p).strip(" ,.:;!?").upper() for p in parts]
        cues = [math.ceil(p[0]["start"]*fps-1e-7) for p in parts]
        a = cues[0]
        end = math.ceil(parts[-1][-1]["end"]*fps)
        hold = max(1.5, .5+.46*sum(map(len, parts)))
        b = max(end+round(.45*fps), cues[-1]+math.ceil((hold+.34)*fps))
        row = dict(frame=a, lines=lines, role=role, features=features, score=sum(features.values()))
        audit.append(row)
        if row["score"] < 5:
            row["decision"] = "review" if row["score"] >= 3 else "skip"
            continue
        if any(not norm(t) or len(t)>22 for t in lines) or len(set(cues)) != len(cues):
            row["decision"] = "review timing or copy"
            continue
        if b > total or any(start < b and stop > a for start, stop in blocked):
            row["decision"] = "skip occupied or short window"
            continue
        if any(v["in"] < b and v["out"] > a and
               (v.get("busy") or any(" "+norm(t)+" " in " "+norm(v.get("text",""))+" "
                                     for t in lines)) for v in speech.get("visible", [])):
            row["decision"] = "prefer existing evidence"
            continue
        event = {"kind":"emphasis", "in":a, "out":b, "lines":lines, "cues":cues}
        candidates.append((row,event))
    chosen = []
    for row,e in sorted(candidates, key=lambda p: -p[0]["score"]):
        if any(e["in"] < prev["out"]+fps and e["out"]+fps > prev["in"] or
               (set(e["lines"]) == set(prev["lines"]) and abs(e["in"]-prev["in"]) < 30*fps)
               for prev in chosen):
            row["decision"] = "skip nearby or repeated emphasis"
        else:
            row["decision"] = "show"
            chosen.append(e)
    return sorted(chosen,key=lambda e:e["in"]), audit
