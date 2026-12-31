"""Editorial warnings are review prompts, never evidence of approval."""
import math
import re
import subprocess

# Normalized placement on a 1920x1080 design canvas for prepared transparent assets.
# Each tuple gives left, top and width. Preserve the original asset ratio.
LAYOUTS = {
    "intro": (640, 340, 640), "chapter": (360, 400, 1200),
    "item": (1380, 80, 480), "comparison": (240, 220, 1440),
    "leaderboard": (200, 110, 1520), "multiplier": (600, 380, 720),
    "warning": (390, 310, 1140), "build": (60, 50, 600),
    "interaction": (440, 200, 1040), "sponsor_transition": (560, 400, 800)
}


def hold(text, fps, wpm=None, technical=False):
    if wpm is not None and not 60 <= wpm <= 300:
        raise ValueError("Check reading speed")
    # The chapter renderer counts the slash as a line break, not a word.
    count = len([w for w in text.split() if w != "/"])
    per_word = max(.46, 60 / wpm) if wpm is not None else .46
    seconds = max(1.5, .5 + count * per_word) + (.4 if technical else 0)
    return math.ceil(seconds * fps - 1e-8)


def components(project):
    size = project.get("size", [1920, 1080])
    templates = project.setdefault("templates", {})
    for key, box in LAYOUTS.items():
        templates.setdefault(key, {"box": [round(v*size[0]/1920) for v in box]})
    fps = project.get("fps", 60)
    for row in project["cuts"]:
        for item in row.get("layers", []):
            layer = {**templates.get(item.get("template"), {}), **item}
            motion = [layer.get(k,0) for k in ("enter","exit")]
            if not all(type(x) is int and x >= 0 for x in motion):
                raise ValueError("Fade lengths must be nonnegative frame counts")
            if "span" in layer and sum(motion) >= layer["span"][1]-layer["span"][0]:
                raise ValueError("No settled frame between fades")
            if "span" not in layer and layer.get("text"):
                begin = layer.get("start", 0)
                length = hold(layer["text"], fps, project.get("wpm"), layer.get("technical"))
                item["span"] = [begin, begin + length + layer.get("enter", 0) + layer.get("exit", 0)]
                if item["span"][1] > row["frames"]:
                    raise ValueError(f"{row['id']}: shorten text or allow more reading time")


def notes(rows, fps, wpm=None):
    warnings, starts = [], []
    for row in rows:
        tag = row["id"]
        focus = []
        for layer in row["layers"]:
            start, end = layer["span"]
            label = f"{tag} / {layer['asset']}"
            text = layer.get("text", "")
            if text and end-start-layer.get("enter", 0)-layer.get("exit", 0) < hold(text, fps, wpm, layer.get("technical")):
                warnings.append(label + ": short reading time")
            if layer.get("repeats_visible"):
                warnings.append(label + ": duplicates visible information")
            if "highlight_of" in layer:
                target = next((x for x in row["layers"] if x["asset"] == layer["highlight_of"]), None)
                if not target or start-target["span"][0] < .4*fps or end > target["span"][1]:
                    warnings.append(label + ": check highlight delay and exit")
            if layer.get("zoom", 1) > 1.2:
                warnings.append(label + ": check context around enlargement")
            if layer.get("focus", bool(text)):
                if any(start < b and end > a for a,b in focus):
                    warnings.append(label + ": competing focal points")
                focus.append((start,end))
                starts.append((row["timeline_frame"]+start, tag))
    starts.sort()
    for (a,_),(b,tag) in zip(starts,starts[3:]):
        if b-a < 5*fps:
            warnings.append(f"{tag}: four focal changes within five seconds")
    return warnings


def inspect(path):
    """One decode pass. Flag near-black, static, silent and full-scale audio candidates."""
    args = ["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-threads","2",
            "-filter_threads","1","-i",str(path),"-map","0:v:0","-map","0:a:0",
            "-vf","blackdetect=d=0.1:pix_th=0.05,freezedetect=n=-55dB:d=1.5",
            "-af","silencedetect=n=-50dB:d=1,astats=metadata=0:reset=0",
            "-f","null","-"]
    p = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise ValueError(p.stderr[-1200:])
    hits = []
    for line in p.stderr.splitlines():
        match = re.search(r"(black_start:|freeze_start:|silence_start:)\s*([\d.]+)", line)
        if match:
            hits.append(f"{match[1]} {match[2]}s")
        peak = re.search(r"Peak level dB: (-?[\d.]+)", line)
        if peak and float(peak[1]) >= -.01 and "Check full-scale audio peaks" not in hits:
            hits.append("Check full-scale audio peaks")
    return hits
