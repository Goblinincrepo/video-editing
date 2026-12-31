"""Local, deterministic emphasis pass over retained narration in output seconds."""
import json
import math
import re
import wave
from collections import Counter
from itertools import combinations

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


def delivery(ws, recurrence):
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


# English discourse cues select spans of the recording. No topic vocabulary is needed.
NUMBER = (r"(?:[+−-]?\d+(?:[.,]\d+)*%?|zero|one|two|three|four|five|six|seven|"
          r"eight|nine|ten|eleven|twelve|twenty|half|double|triple)")
LIMIT = re.compile(r"\b(?:up to|at least|at most|no (?:more|less) than|"
                   r"(?:a )?(?:minimum|maximum) of|under|over|exactly|about|roughly|"
                   r"around|nearly|almost|approximately|more than|less than) " + NUMBER + r"(?!\w)")
INTRO = re.compile(r"^(?:(?:the (?:main |key |biggest |most important )?(?:takeaway|point|risk|problem|"
                   r"difference|mistake|advantage|trick|reason)|the most important thing|what (?:really )?matters) "
                   r"is(?: that)?|remember(?: that)?|keep in mind(?: that)?)[: ,]+")
DEFINITION = re.compile(r"^(?:(?:we|i) call (?:this|that|it)|(?:this is|that's|it's) "
                        r"(?:known as|called)|the term (?:for this )?is) ")
CONTEXT = re.compile(r"\b(?:if|unless|until|except|when|depending|provided|assuming|"
                     r"might|may|maybe|probably|possibly|sometimes|usually|instead|whereas|"
                     r"however|though|although|but|or|otherwise|without|before|after)\b")
FILLER = frozenset("""a an the is are was were do did does it its to of for from as by in
    on at and or but with then that this these those you your i my me we our they their
    he she them have has had can will would should could might going get got just actually
    how where what which why when so now more really very like want need also there here
    only if than be been being not all one two three about thing things let know little
    bit much already good bad very quite still make some other even right look see""".split())


def topics(ws):
    """Index exact repeated phrases once per sentence, excluding conversational glue."""
    tokens = [norm(w["word"]) for w in ws]
    for i, token in enumerate(tokens):
        if not token.isalpha() or token in FILLER:
            continue
        for j in range(i+1, min(i+4, len(ws))):
            if ws[j-1]["word"].endswith((",", ";", ":")) or not tokens[j].isalpha():
                break
            if tokens[j] in FILLER:
                if tokens[j] in ("of", "the", "for"):
                    continue
                break
            yield " ".join(tokens[i:j+1]), ws[i:j+1]


def recurring(groups, fps):
    """Frequency is a review signal. Prefer specific phrases over equally frequent subsets."""
    counts = Counter()
    first = {}
    for ws in groups:
        found = dict(topics(ws))
        counts.update(found.keys())
        for name, span in found.items():
            first.setdefault(name, span)
    reported = set()
    for name in sorted(counts, key=lambda t: (-counts[t], -len(t.split()))):
        if counts[name] < 2:
            break
        span = first[name]
        if any(t in reported for t,_ in topics(span)):
            continue
        reported.update(t for t,_ in topics(span))
        yield dict(frame=math.ceil(span[0]["start"]*fps-1e-7), lines=[name.upper()],
                   role="topic", features={"sentences":counts[name]}, score=3,
                   decision="review recurring phrase")


def wrap(span):
    """Balance short lines without truncating copy or orphaning a modifier."""
    def cost(parts):
        widths = [len(" ".join(w["word"] for w in p).rstrip(".,!?")) for p in parts]
        orphan = sum(norm(p[-1]["word"]) in FILLER-{"one","two","three"} or
                     norm(p[-1]["word"]) in {"never", "avoid", "least", "most", "roughly"}
                     for p in parts[:-1])
        return max(widths) + 12*orphan + 9*(len(parts)-1)

    if len(span) > 9 or len(" ".join(w["word"] for w in span).rstrip(".,!?")) <= 22:
        return [span]
    options = [[span]]
    for count in (1, 2):
        for cuts in combinations(range(2, len(span)-1), count):
            parts = [span[a:b] for a,b in zip((0,)+cuts, cuts+(len(span),))]
            if all(len(p) >= 2 for p in parts):
                options.append(parts)
    return min(options, key=cost)


def phrase(ws):
    """Take a complete claim or bounded quantity. Uncertain scope stays in review."""
    words = [w["word"].lower().replace("’", "'").rstrip(".,;:!?") for w in ws]
    i = 0
    while i < len(ws)-1 and words[i] in ("well", "so", "now", "and", "but"):
        i += 1
    full = " ".join(words[i:])
    intro = INTRO.match(full)
    definition = DEFINITION.match(full)
    limit = LIMIT.search(full)
    start = i
    role = None
    if intro:
        start += len(intro.group().split())
        role = "takeaway"
    elif definition:
        start += len(definition.group().split())
        role = "definition"
    elif re.match(r"^(?:never|avoid|stop|don't|do not|make sure|you (?:must|should) never) ", full):
        role = "warning"
    elif re.match(r"^(?:(?:i|we) (?:strongly )?recommend|you (?:should|must|need to|have to)|"
                  r"(?:choose|pick|prioritize|use|skip|always)) ", full):
        role = "decision"
    elif re.match(r"^(?:it's|it is|that's|that is|this is) not .+,? (?:it's|it is|but|this is|that's) ", full):
        role = "contrast"
    elif re.search(r"\b(?:can only|only (?:get|have|need)|requires?|needs?|must have|has to) ", full):
        role = "requirement"
    elif re.search(r"\b(?:doubles|triples|halves|cuts? .+ in half|lets you|"
                   r"allows you to|(?:that|this|which) means|as a result)\b", full):
        role = "result"
    elif limit:
        start += len(full[:limit.start()].split())
        role = "limit"
    if not role or start >= len(ws):
        return None
    span = ws[start:]
    if role == "limit":
        for j, w in enumerate(span):
            if w["word"].endswith((",", ";")):
                span = span[:j+1]
                break
    # Keep surrounding restrictions visible to the reviewer instead of rewriting the claim.
    uncertain = (CONTEXT.search(full) or len(span) > 8 or len(span) < 2 or
                 words[-1] in {"it", "both", "them", "that", "these", "those"} or
                 words[-1] in {"a","an","the","to","and","of","for","is","than","as","by","with"} or
                 any(w["word"].endswith((",", ";")) for w in span[:-1]))
    if role == "definition" and len(span) > 4:
        uncertain = True
    if role == "contrast":
        uncertain = len(span) > 8 or CONTEXT.search(full.replace(" but ", " "))
    if role == "limit":
        prefix = full[:limit.start()]
        if re.search(r"\b(?:not|never|no|only|just|almost|roughly|about|nearly|around|"
                     r"approximately|between|minus|below|above|exceeds?)\b|n't\b", prefix):
            return role, [ws], {"check context": 3}
        uncertain = (uncertain or start+len(span) < len(ws) or
                     len(span) <= len(limit.group().split()) or LIMIT.search(full, limit.end())
                     or re.search(r"\b(?:is|are|was|were|and|to get|because)\b", full[limit.end():]))
    if uncertain:
        return role, [span if role == "limit" else ws], {"check context": 3}
    score = {"explicit "+role: 4, "compact phrase": 1}
    if any(w.get("stress") for w in span):
        score["spoken stress"] = 1
    return role, wrap(span), score


def proposal(ws, recurrence):
    if "?" in ws[-1]["word"]:
        return None
    group = delivery(ws, recurrence)
    if group and group[0] == "structure" and sum(group[2].values()) >= 5:
        return group
    return phrase(ws) or group


def duplicates(role, lines, text):
    """Compare whole phrases across line wraps and bare labels following a simple directive."""
    visible = " "+norm(text)+" "
    if role == "structure":
        return any(" "+norm(line)+" " in visible for line in lines)
    label = norm(" ".join(lines))
    if role == "decision":
        label = re.sub(r"^(?:use|pick|choose) (?:the )?", "", label)
    return " "+label+" " in visible


def focus_words(lines, *, peers=False, stress=()):
    """One focus per idea, independent of line wrapping. Equal ideas each get one."""
    result = [None]*len(lines)
    groups = [[] for _ in lines] if peers else [[]]
    for row,line in enumerate(lines):
        for col,raw in enumerate(line.split()):
            token = raw.casefold().replace("’", "'").strip(".,:;!?\"()")
            groups[row if peers else 0].append((row,col,token))
    for group in groups:
        bounded = re.search(r"\bno (?:more|less) than\b", " ".join(t for _,_,t in group))

        def priority(entry):
            row,col,word = entry
            if word == "no" and bounded:
                return 0
            if word in {"never","avoid","stop","not","no"} or word.endswith("n't"):
                return 9
            if re.fullmatch(NUMBER, word) or re.search(r"\d", word):
                return 8
            if word in {"doubles","triples","halves"}:
                return 7
            if word in FILLER or word in {"up","down","must","should","very","really",
                                         "always","roughly","approximately","least","most"}:
                return 0
            if (row,col) in stress:
                return 6
            if word in {"choose","use","pick","recommend","prioritize","keep"}:
                return 1
            return 3

        # A trailing descriptive noun usually carries more meaning than its lead-in.
        row,col,_ = max(reversed(group), key=priority)
        result[row] = col
    return result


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
        if role != "structure":
            row["sentence"] = " ".join(w["word"] for w in ws)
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
               (v.get("busy") or duplicates(role, lines, v.get("text","")))
               for v in speech.get("visible", [])):
            row["decision"] = "prefer existing evidence"
            continue
        stress = {(i,j) for i,p in enumerate(parts) for j,w in enumerate(p) if w.get("stress")}
        row["focus"] = focus_words(lines, peers=role=="structure", stress=stress)
        event = {"kind":"emphasis", "in":a, "out":b, "lines":lines, "cues":cues,
                 "focus":row["focus"]}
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
    audit.extend(recurring(groups, fps))
    return sorted(chosen,key=lambda e:e["in"]), audit
