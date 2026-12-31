"""Goblin Inc channel graphics. Frames are zero-based, OUT is exclusive.
The 1280 x 720 coordinate system scales to the requested output size.
See README.md for the small JSON program and rendering commands.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE / "Fonts"
MARK = HERE / "Gold-Goblin.png"
IVORY = "#fff8eb"
GOLD = "#ffce3c"
BLUE = "#acebff"
INK = "#0e081c"
LOGO_HASH = "10d3799ab2546300f32ba071821ffb656cccdb90b98022ec5aa708bfcb2520c0"


def verify():
    hashes = json.loads((HERE / "kit.json").read_text(encoding="utf8"))
    expected_files = {"Chapter-Intros/intros.py", "Graphics/channel.py", "Graphics/emphasis.py",
                      "Graphics/Gold-Goblin.png",
                      "Graphics/Fonts/Anton.ttf", "Graphics/Fonts/Barlow-SemiBold.ttf",
                      "Graphics/Fonts/BarlowCondensed-ExtraBoldItalic.ttf",
                      "Graphics/Fonts/anton-OFL.txt", "Graphics/Fonts/barlow-OFL.txt"}
    if set(hashes) != expected_files:
        raise ValueError("Restore the complete kit manifest")
    for name, expected in hashes.items():
        data = (HERE.parent / name).read_bytes()
        if name.endswith((".py", ".txt")):
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Restore {name} from the same repository revision")
    if hashlib.sha256(MARK.read_bytes()).hexdigest() != LOGO_HASH:
        raise ValueError("Wrong channel artwork")
    return len(hashes)


@lru_cache(None)
def emphasis_module():
    spec = importlib.util.spec_from_file_location("channel_emphasis", HERE/"emphasis.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(None)
def chapter_module():
    path = HERE.parent / "Chapter-Intros" / "intros.py"
    spec = importlib.util.spec_from_file_location("chapter_intros", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(6)
def chapter(preset, lines, height, hold):
    return chapter_module().Intro(preset, FONTS, MARK, lines, height, hold)


def intro(event, height):
    preset = event.get("preset", "01")
    if preset not in ("01", "02", "05"):
        raise ValueError("Use current preset 01, 02 or 05")
    if "hold" in event and type(event["hold"]) != int:
        raise ValueError("Use integer reading frames at 60 fps")
    return chapter(preset, tuple(event["lines"]), height, event.get("hold"))


def clamp(t):
    return min(1, max(0, t))


def ease(t):
    t = clamp(t)
    return t*t*(3-2*t)


def rise(t):
    u = clamp(t)-1
    return 1 + 2.45*u**3 + 1.45*u*u


def place(canvas, art, x, y, strength=1):
    if strength <= 0:
        return
    if strength < 1:
        art = art.copy()
        art.putalpha(art.getchannel("A").point(lambda v: v*strength))
    canvas.alpha_composite(art, (round(x-art.width/2), round(y-art.height/2)))


def shadow(image, scale):
    pad = round(25*scale)
    result = Image.new("RGBA", (image.width+2*pad, image.height+2*pad))
    for delta, radius in [(5, 7), (4, 2)]:
        mask = Image.new("L", result.size)
        mask.paste(image.getchannel("A"), (pad, pad+round(delta*scale)))
        mask = mask.filter(ImageFilter.GaussianBlur(radius*scale))
        result.paste((6, 3, 15, 235), (0, 0, *result.size), mask)
    result.alpha_composite(image, (pad, pad))
    return result


def glint(image, t, strength):
    if not 0 < t < 1:
        return image
    w, h = image.size
    r = max(10, int(.15*w))
    mid = t*(w+.42*h+2*r)-r
    m = Image.new("L", image.size)
    draw = ImageDraw.Draw(m)
    for u in range(20, 0, -1):
        k = u*r/20
        draw.polygon([(mid-k, 0), (mid+k, 0), (mid+k-.42*h, h),
                      (mid-k-.42*h, h)], fill=round(strength*(1-u/21)))
    out = image.copy()
    out.paste((255, 244, 199, 255), (0, 0, w, h), ImageChops.multiply(m, image.getchannel("A")))
    out.putalpha(image.getchannel("A"))
    return out


@lru_cache(96)
def letters(s, height, color, width, scale, highlight=None):
    """Fit the actual ink bounds, including the 0.14 shear. No horizontal squashing."""
    if not s.strip():
        raise ValueError("Empty caption")
    f = ImageFont.truetype(str(FONTS/"Anton.ttf"), 220)
    l, t, r, b = f.getbbox(s)
    img = Image.new("RGBA", (r-l+50, b-t+50))
    ImageDraw.Draw(img).text((25-l, 25-t), s, font=f, fill=color,
                             stroke_width=6, stroke_fill=INK)
    if highlight is not None:
        # Copy a span of the same shaped line before shear. No new spacing or shadows.
        index, accent = highlight
        word = list(re.finditer(r"\S+", s))[index]
        half_space = f.getlength(" ")/2
        left = round(25-l+f.getlength(s[:word.start()])-half_space) if word.start() else 0
        right = round(25-l+f.getlength(s[:word.end()])+half_space) if word.end()<len(s) else img.width
        tinted = Image.new("RGBA", img.size)
        ImageDraw.Draw(tinted).text((25-l, 25-t), s, font=f, fill=accent,
                                    stroke_width=6, stroke_fill=INK)
        img.paste(tinted.crop((left, 0, right, img.height)), (left, 0))
    img = img.transform((img.width+int(img.height*.15), img.height),
                        Image.Transform.AFFINE, (1, .14, -.14*img.height, 0, 1, 0),
                        Image.Resampling.BICUBIC)
    img = img.crop(img.getbbox())
    factor = min((height+4)*scale/img.height, width*scale/img.width)
    if img.height*factor < .72*(height+4)*scale:
        raise ValueError("Shorten the line or widen its clear area: " + s)
    return shadow(img.resize((round(img.width*factor), round(img.height*factor)),
                             Image.Resampling.LANCZOS), scale)


@lru_cache(6)
def mark(w):
    with Image.open(MARK) as image:
        return image.convert("RGBA").resize((w, round(w*image.height/image.width)),
                                            Image.Resampling.LANCZOS)


def brand(z, dt, left, s, closing=False):
    """Centered spin, horizontal reveal and shared release. Closing is a quiet resolve."""
    if closing:
        f = ease(dt/.30)
        z.paste((9, 5, 24, round(152*f)), (0, 0, *z.size))
        place(z, shadow(mark(round(179*s)), s), 397*s, 365*s, f)
        place(z, letters("GOBLIN INC", 86, IVORY, 403, s), 737*s, 355*s, f)
        z.alpha_composite(Image.new("RGBA", z.size, (0, 0, 0, round(255*(1-ease((left-1/60)/.39))))))
        return
    f = min(ease(dt/.17), ease((left-1/60)/.28))
    z.paste((10, 5, 25, round(136*f)), (0, 0, *z.size))
    q = ease((dt-.32)/.58)
    x = (640-212*q)*s
    y = 354*s
    w = round(180*s*(.40+.60*rise(dt/.54)))
    logo = mark(w).rotate(342*(1-rise(dt/.66)), Image.Resampling.BICUBIC, expand=True)
    if q:
        text = glint(letters("GOBLIN INC", 86, IVORY, 403, s), (dt-1.08)/.8, 100)
        u = round(x+315*s-(1-q)*text.width-text.width/2)
        cut = max(0, round(x-u))
        if cut < text.width:
            place(z, text.crop((cut, 0, text.width, text.height)),
                  u+(cut+text.width)/2, y, f)
    place(z, shadow(glint(logo, (dt-.85)/.65, 95), s), x, y, f)


@lru_cache(24)
def trim(w, h, s, fill):
    pad = round(12*s)
    q = Image.new("RGBA", (w+2*pad, h+2*pad))
    box = (pad, pad, pad+w-1, pad+h-1)
    draw = ImageDraw.Draw(q)
    draw.rounded_rectangle(box, 4*s, outline=(82, 200, 255, 190), width=round(5*s))
    q = q.filter(ImageFilter.GaussianBlur(4*s))
    ImageDraw.Draw(q).rounded_rectangle(box, 4*s, outline=BLUE, width=round(2*s),
                                       fill=(65, 158, 240, fill) if fill else None)
    return q


def rim(z, x, y, w, h, t, s, p=1, fill=0):
    place(z, trim(w, h, s, fill), x, y, p)
    if 0 < t < 1.1:
        u = ease(t/1.1)
        flash = Image.new("RGBA", (int(76*s), int(18*s)))
        ImageDraw.Draw(flash).ellipse((5*s, 7*s, 71*s, 11*s), fill="white")
        place(z, flash.filter(ImageFilter.GaussianBlur(2*s)), x+w*(u-.5), y-h/2,
              p*min(1, u*6, (1-u)*6))


@lru_cache(24)
def source(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


@lru_cache(24)
def panel(path, box, w, h, s):
    im = source(path)
    a, b, c, d = box
    if not (0 <= a < c <= im.width and 0 <= b < d <= im.height):
        raise ValueError(f"Crop outside asset {path.name}")
    k = min(w*s/(c-a), h*s/(d-b))
    iw, ih = round(k*(c-a)), round(k*(d-b))
    img = im.crop(box).resize((iw, ih), Image.Resampling.LANCZOS)
    return shadow(img, s), iw, ih, k


def card_offset(e, dt, fps, room_x, room_y):
    """Travel in 720p units. Ease to the exact reading position before a stat lift."""
    entry = 1-rise(dt/.42)
    drift = ease(dt/.50)
    for a, b, *_ in e.get("hits", []):
        start, end = (a-e["in"])/fps, (b-e["in"])/fps
        drift = min(drift, ease(max(start-dt, dt-end)/.70))
        entry *= ease((start-dt)/.25)
    dx = math.copysign(22, e["at"][0]-640)*entry
    dy = 20*entry - 7*drift*math.sin(math.pi*dt/2)
    # Scale the travel near a boundary instead of clipping or flattening peaks.
    return dx*clamp(room_x/22), dy*clamp(room_y/20)


def moving_panel(z, art, iw, ih, x, y, dx, dy, dt, s, f):
    # Move the trim, glint and panel together. Preserve exact pixels at rest.
    layer = art.copy()
    rim(layer, layer.width/2, layer.height/2, iw, ih, dt-.17, s, .76)
    ix, iy = round(dx), round(dy)
    if (ix, iy) != (dx, dy):
        layer = layer.transform(layer.size, Image.Transform.AFFINE,
                                (1, 0, ix-dx, 0, 1, iy-dy), Image.Resampling.BICUBIC)
    place(z, layer, round(x-layer.width/2)+layer.width/2+ix,
          round(y-layer.height/2)+layer.height/2+iy, f)


def card(z, path, e, dt, left, s, n, fps):
    im = source(path)
    board = e["kind"] == "board"
    box = (0, 0, *im.size) if board else tuple(e.get("crop", (0, 0, *im.size)))
    w, h = (1280, 720) if board else e.get("fit", [375, 530])
    art, iw, ih, k = panel(path, box, w, h, s)
    x, y = (640, 360) if board else e["at"]
    if not board and (iw/2 > s*min(x, 1280-x)+1 or ih/2 > s*min(y, 720-y)+1):
        raise ValueError("Panel would clip: " + e["asset"])
    f = min(ease(dt/.16), ease(left/.17))
    if board:
        place(z, art, x*s, y*s, f)
    else:
        dx, dy = card_offset(e, dt, fps, min(x, 1280-x)-iw/(2*s), min(y, 720-y)-ih/(2*s))
        moving_panel(z, art, iw, ih, x*s, y*s, dx*s, dy*s, dt, s, f)
    for a, b, l, u, r, v in e.get("hits", []):
        if not (box[0] <= l < r <= box[2] and box[1] <= u < v <= box[3]):
            raise ValueError("Highlight outside visible source: " + e["asset"])
        if not a <= n < b:
            continue
        t = (n-a)/fps
        strength = min(f, ease(t/.16), ease((b-n)/fps/.15))
        xx = x*s + (l+r-box[0]-box[2])*k/2
        yy = y*s + (u+v-box[1]-box[3])*k/2
        scale = k if board else k*(1+.2*rise(t/.30))
        lw, lh = round((r-l)*scale), round((v-u)*scale)
        if not board:
            if lw/2 > min(xx, z.width-xx) or lh/2 > min(yy, z.height-yy):
                raise ValueError("Move card inward to fit emphasized line")
            line = im.crop((l, u, r, v)).resize((lw, lh), Image.Resampling.LANCZOS)
            place(z, glint(line, t/.9, 48), xx, yy, strength)
        if board and t < 1.1:
            wash = Image.new("RGBA", (lw, lh), (68, 162, 235, 255))
            place(z, glint(wash, t/1.1, 230), xx, yy, .13*strength*(1-ease(t/1.1)))
        rim(z, xx, yy, lw, lh, t, s, strength, 33 if board else 0)


@lru_cache(4)
def soft_focus(width, height, wide):
    """Low-contrast wash beneath floating comparisons. Taper before the chat and bar."""
    y, x = np.ogrid[-1:1:height*1j, -1:1:width*1j]
    focus = np.exp(-((x/(.99 if wide else .48))**4 + ((y+.045)/.76)**6))
    mask = np.clip((.70-y)*6, 0, 1)*focus
    im = Image.new("RGBA", (width, height), INK)
    im.putalpha(Image.fromarray(np.uint8(255*mask)))
    return im


def backdrop(z, s, e, t, left):
    kind = e["kind"]
    if kind == "note":
        x, y = e.get("at", TYPE[kind][:2])
        width = e.get("width", TYPE[kind][-1])
        im = soft_focus(round((width+180)*s), round(280*s), True)
        place(z, im, (x+width/2)*s, (y+30)*s, .52*min(ease(t/.21), ease(left/.23)))


def guest(z, name, t, left, s):
    text = letters(name, 63, IVORY, 645, s)
    badge = Image.new("RGBA", (round(98*s), round(68*s)))
    draw = ImageDraw.Draw(badge)
    draw.rounded_rectangle((0, 0, badge.width-1, badge.height-1), 15*s, "#ed1726")
    draw.polygon([(39*s, 15*s), (39*s, 53*s), (69*s, 34*s)], "white")
    f = min(ease(t/.19), ease(left/.19))
    place(z, shadow(badge, s), 630*s-(text.width-50*s)/2, 355*s, f)
    place(z, text, 701*s, 355*s, f)


# Each tuple is x, y, first and second cap heights, baseline spacing and max width.
TYPE = {"label": (36, 41, 37, 40, 53, 510),
        "emphasis": (640, 335, 70, 70, 96, 740),
        "note": (48, 159, 29, 39, 56, 510),
        "compare": (640, 323, 36, 54, 73, 414),
        "choice": (640, 256, 35, 35, 56, 414),
        "steps": (640, 267, 35, 35, 64, 540),
        "verdict": (640, 312, 32, 48, 68, 540),
        "metric": (640, 239, 36, 120, 121, 535),
        "credit": (36, 49, 31, 31, 42, 425),
        "single": (640, 360, 44, 44, 52, 770)}


CONNECTOR = re.compile(r"\b(?:VS\.?|VERSUS|OR)\s", re.I)


def check_text(e):
    kind, lines = e["kind"], e["lines"]
    count = len(lines)
    allowed = ((1, 2, 3) if kind == "emphasis" else (2, 3) if kind == "steps" else (1,) if kind in ("single", "credit")
               else (3,) if kind == "metric" else (2,))
    if count not in allowed or not all(isinstance(t, str) and t.strip() for t in lines):
        raise ValueError(f"Check {kind} line count and copy")
    if kind == "emphasis":
        focus = e.get("focus", [None]*count)
        if (not isinstance(focus, list) or len(focus) != count or
                any(i is not None and (type(i) is not int or not 0 <= i < len(t.split()))
                    for t,i in zip(lines,focus))):
            raise ValueError("Supply a zero-based focus word index or null per emphasis line")
        cues = e.get("cues", [])
        if (len(cues) != count or any(type(n) != int for n in cues) or
                cues != sorted(set(cues)) or not e["in"] <= cues[0] or cues[-1] >= e["out"]):
            raise ValueError("Supply one ordered spoken frame per emphasis line")
    if kind == "choice":
        if e.get("join", "VS") not in ("VS", "OR", "AND", "+"):
            raise ValueError("Use VS, OR, AND or + between equal terms")
        if any(CONNECTOR.match(t.strip()) for t in lines):
            raise ValueError("Put the connector in join, separate from both choices")
    elif "join" in e:
        raise ValueError("Use choice for a separate connector")


@lru_cache(64)
def matched_lines(lines, height, width, s, styles=()):
    """Use the same ink height for every peer, even when only one line hits the width limit."""
    def render(h):
        return tuple(letters(t.upper(), h, color, width, s, highlight)
                     for t,(color,highlight) in zip(lines, styles or [(IVORY,None)]*len(lines)))
    art = render(height)
    if len({im.height for im in art}) == 1:
        return tuple(art)
    target = min(im.height for im in art) - 2*round(25*s)
    return render(target/s-4)


def emphasis_layout(e, s, accents):
    x, y, size, _, step, width = TYPE["emphasis"]
    lines = tuple(e["lines"])
    x, y = e.get("at", (x, y-step*(len(lines)-1)/2))
    width = e.get("width", width)
    styles = []
    for line,index in zip(lines, e.get("focus", [None]*len(lines))):
        words = line.split()
        color = accents.get(line.casefold())
        highlight = None
        if color is None and index is not None:
            highlight = (index, accents.get(words[index].casefold(), GOLD))
        styles.append((color or IVORY, highlight))
    images = matched_lines(lines, size, width, s, tuple(styles))
    layout = []
    for i,image in enumerate(images):
        cy = y+step*i
        if image.width/2 > min(x,1280-x)*s or image.height/2 > min(cy,720-cy)*s:
            raise ValueError("Move the emphasis stack inside the frame")
        layout.append((image, x*s, cy*s))
    return layout


def peer_caption(z, e, dt, left, s):
    kind = e["kind"]
    x, y, size, _, step, width = TYPE[kind]
    x, y = e.get("at", (x, y))
    width = e.get("width", width)
    choice = kind == "choice"
    lines = tuple(e["lines"]) if choice else tuple(f"{i}. {t}" for i, t in enumerate(e["lines"], 1))
    items = list(matched_lines(lines, size, width, s))
    if choice:
        items.insert(1, letters(e.get("join", "VS"), 22, GOLD, width, s))
    strength = min(ease(dt/.22), ease(left/.22))
    for i, image in enumerate(items):
        cy = y+step*i
        if (image.width/2-round(25*s) > min(x, 1280-x)*s or
                not 24 <= cy <= 688):
            raise ValueError(f"Move {kind} inside the frame")
        place(z, image, x*s, (cy+8*(1-ease(dt/.24)))*s, strength)


def caption(z, e, dt, left, s):
    kind = e["kind"]
    check_text(e)
    if kind in ("choice", "steps"):
        return peer_caption(z, e, dt, left, s)
    x, y, h1, h2, step, width = TYPE[kind]
    x, y = e.get("at", (x, y))
    align_left = kind in ("label", "note", "credit")
    width = e.get("width", width)
    lines = e["lines"]
    for i, line in enumerate(lines):
        t = dt-i*(.05 if kind == "label" else .12)
        f = min(ease(t/.22), ease(left/.22))
        color = GOLD if i == 0 and len(lines) > 1 else IVORY
        size = [h1, h2, 32][i]
        image = letters(line if kind == "credit" else line.upper(), size, color, width, s)
        cx = x*s + (image.width/2-round(25*s) if align_left else 0)
        cy = (y + (236 if i == 2 else step*i))*s
        if cx-image.width/2 < -25*s or cx+image.width/2 > z.width+25*s or not size*s/2 <= cy <= z.height-size*s/2:
            raise ValueError("Text outside frame: " + line)
        if align_left:
            cx -= 25*s*(1-ease(t/.24))
        else:
            cy += 10*s*(1-ease(t/.24))
        place(z, image, cx, cy, f)



def video_events(doc):
    """Resolve one chapter style per video without modifying the supplied edit plan."""
    rule = doc.get("transition")
    if rule is not None:
        if not isinstance(rule, dict) or rule.get("preset") not in ("01", "02", "05"):
            raise ValueError("Use current preset 01, 02 or 05 for the video")
        if not isinstance(rule.get("trigger"), str) or not rule["trigger"].strip():
            raise ValueError("Name the change that triggers a chapter transition")
        preset = rule["preset"]
    else:
        # Older plans specify a preset on each chapter, with 01 as the historical default.
        preset = None
    events = []
    for event in doc["events"]:
        if event["kind"] == "chapter":
            selected = event.get("preset", rule["preset"] if rule else "01")
            if preset is not None and selected != preset:
                raise ValueError(f"Mixed chapter styles at {event['in']}. Keep preset {preset}.")
            preset = selected
            event = dict(event, preset=selected)
        events.append(event)
    return events


def check_plan(doc):
    """Compare independent expectations with the scheduled events. No editorial inference."""
    fps, total = doc["fps"], doc["frames"]
    if type(fps) != int or fps not in (30, 60) or type(total) != int or total <= 0:
        raise ValueError("Use 30 or 60 fps and a positive frame count")
    events = video_events(doc)
    rule = doc.get("transition")
    matched = set()
    warnings, errors = [], []
    assets = set(doc.get("assets", {}))
    used = set()
    chapters = doc["chapters"]
    starts = [a for a, title in chapters]
    if not starts or starts[0] != 0 or any(not title.strip() for a, title in chapters):
        errors.append("Set the first titled chapter at frame 0")
    for a, b in zip(starts, starts[1:]+[total]):
        if not 0 <= a < b <= total or type(a) != int:
            errors.append(f"Invalid chapter at {a}")
        elif (b-a) < 10*fps:
            warnings.append(f"Short chapter at {a}. Merge for manual YouTube timestamps.")
    if len(chapters) < 3:
        warnings.append("Fewer than three chapters. Check suitability for manual chapters.")
    unplaced = set()
    for i, e in enumerate(events):
        a, b, kind = e["in"], e["out"], e["kind"]
        if type(a) != int or type(b) != int or not 0 <= a < b <= total:
            errors.append(f"Bad range for event {i}: {a}..{b}")
        if kind in ("open", "close", "chapter"):
            for other in events:
                if other is not e and other["in"] < b and other["out"] > a:
                    errors.append(f"Competing {other['kind']} over {kind} at {a}")
        if kind == "chapter":
            item = intro(e, 720)
            count = math.ceil(item.length*fps/60)
            swap = a + math.floor(item.cut*fps/60 + .5)
            if b-a != count:
                errors.append(f"Use {count} frames for {item.name} at {a}")
            if swap not in doc.get("cuts", []):
                errors.append(f"Schedule the incoming picture for {item.name} at {swap}")
            if item.id != "02" and a < .05*fps:
                errors.append("Leave 50 ms for the chapter sound")
        elif kind == "open":
            if a != 0 or b != round(2.5*fps):
                errors.append("Opening should run from frame zero for 2.5 s")
        elif kind == "close":
            if b != total or b-a < round(1.5*fps):
                errors.append("Close on the final frame with at least 1.5 s")
        elif kind in ("card", "board", "spot"):
            if kind != "spot":
                used.add(e["asset"])
                if e["asset"] not in assets:
                    errors.append(f"Unknown asset {e['asset']}")
                for u, v, *box in e.get("hits", []):
                    if len(box) != 4 or not a <= u < v <= b:
                        errors.append(f"Invalid highlight at {u}")
                    if u-a < .25*fps:
                        warnings.append(f"Check for early highlight of {e['asset']} at {u}")
        elif kind == "guest":
            if not e.get("name", "").strip():
                errors.append(f"Missing guest name at {a}")
        elif kind in TYPE:
            check_text(e)
            if kind in ("label", "note", "compare", "verdict") and any(
                    CONNECTOR.search(t.strip()) for t in e["lines"]):
                warnings.append(f"Possible equal choices at {a}. Use choice for alternatives. "
                                "Reserve unequal emphasis for a spoken conclusion.")
            elif kind == "compare":
                warnings.append(f"Classify comparison at {a}. Use choice for peers, note for "
                                "a consequence or verdict for an explicit recommendation.")
            if kind in ("label", "note", "compare", "choice", "steps", "verdict") and "at" not in e:
                if kind in unplaced:
                    warnings.append(f"Repeated default {kind} at {a}. Choose 'at' for this shot "
                                    "after checking the subject, cursor and HUD through the hold.")
                unplaced.add(kind)
            if kind == "label" and not 3*fps <= b-a <= 6.5*fps:
                warnings.append(f"Review label duration at {a}")
            if kind == "emphasis" and b-e["cues"][-1] < 1.84*fps:
                warnings.append(f"Short hold after the last spoken term at {a}")
            if kind not in ("label", "credit") and b-a < fps*(1.1+.30*sum(len(s.split()) for s in e["lines"])):
                warnings.append(f"Read aloud and check hold at {a}")
        else:
            errors.append(f"Unknown treatment {kind} at {a}")
    for kind in ("open", "close"):
        if sum(e["kind"] == kind for e in events) != 1:
            if doc.get("exceptions", {}).get(kind, "").strip():
                warnings.append(kind+" exception: "+doc["exceptions"][kind])
            else:
                errors.append(f"Expected one {kind} or a specific exception")
    for name in assets-used:
        if not doc.get("unused", {}).get(name, "").strip():
            errors.append(f"Unaccounted asset {name}")
    for name in doc.get("unused", {}):
        if name not in assets or name in used:
            errors.append(f"Check unused entry {name}")
    if not doc.get("beats"):
        errors.append("Map the spoken beats before scheduling artwork")
    for beat in doc.get("beats", []):
        anchor, cue = beat["frame"], beat["cue"]
        n = beat.get("read", anchor)
        if (type(anchor) != int or type(n) != int or not 0 <= anchor <= n < total
                or n-anchor > fps or not cue.strip()):
            errors.append(f"Check cue at {n}")
            continue
        if beat.get("chapter") and not any(abs(a-anchor) <= fps for a in starts):
            errors.append(f"Missing navigation point for {cue}")
        on = [e for e in events if e["in"] <= n < e["out"]]
        if beat.get("exception", "").strip():
            warnings.append(f"{cue} — {beat['exception']}")
            continue
        major = beat.get("major")
        if rule and ("change" in beat or major is True):
            change = beat.get("change")
            if not isinstance(change, str) or not change.strip():
                errors.append(f"Classify the change for {cue}")
                continue
            expected = change == rule["trigger"]
            if major is not None and major != expected:
                errors.append(f"Conflicting transition rule for {cue}")
            major = expected
        if major is False or beat.get("image_only"):
            until = beat.get("until", n+1)
            if type(until) != int or not n < until <= total:
                errors.append(f"Check end of cue {cue} at {anchor}")
                continue
            for e in events:
                if e["in"] >= until or e["out"] <= anchor:
                    continue
                if e["kind"] == "chapter":
                    errors.append(f"Unexpected chapter transition during {cue} at {anchor}")
                if beat.get("image_only") and e["kind"] in TYPE and e["kind"] != "credit":
                    errors.append(f"Remove redundant {e['kind']} during {cue} at {anchor}")
        visible = [e for e in on if e["kind"] in ("card", "board")
                   and min(n-e["in"],e["out"]-n) >= .12*fps]
        for name in beat.get("show", []):
            if not any(e["asset"] == name for e in visible):
                errors.append(f"{cue} at {n} needs {name}")
        if "pair" in beat:
            pair = beat["pair"]
            sides = sorted((e["at"][0], e["asset"]) for e in visible if e["kind"] == "card")
            if (len(sides) != 2 or [name for x, name in sides] != pair
                    or not sides[0][0] < 640 < sides[1][0] or pair[0] == pair[1]):
                errors.append(f"Check left and right comparison for {cue} at {n}: {pair}")
        if "version" in beat:
            want = beat["version"].casefold().strip()
            if not want or not any(e["kind"] == "label" and want == e["lines"][0].casefold().strip()
                                   and min(n-e["in"],e["out"]-n) >= .18*fps for e in on):
                errors.append(f"Missing version label for {cue}")
        if major:
            for e in on:
                if e["kind"] != "chapter":
                    continue
                item = intro(e, 720)
                if item.enter <= (n-e["in"])*60/fps < item.length-item.exit:
                    if rule and e["in"] in matched:
                        errors.append(f"Repeated transition cue for the same title at {e['in']}")
                    matched.add(e["in"])
                    break
            else:
                errors.append(f"Missing visual transition for {cue}")
    if rule:
        for e in events:
            if e["kind"] == "chapter" and e["in"] not in matched:
                errors.append(f"Chapter at {e['in']} has no matching {rule['trigger']} cue")
    if errors:
        raise ValueError("\n".join(errors))
    return warnings


class Film:
    def __init__(self, plan, height=1080):
        verify()
        plan = Path(plan)
        self.doc = json.loads(plan.read_text(encoding="utf-8-sig"))
        self.root = plan.resolve().parent
        self.warnings = check_plan(self.doc)
        self.accents = {k.casefold():v for k,v in self.doc.get("accents", {}).items()}
        self.decisions = []
        if self.doc.get("speech"):
            detector = emphasis_module()
            for e in self.doc["events"]:
                if e["kind"] == "emphasis" and "focus" not in e:
                    e["focus"] = detector.focus_words(e["lines"], peers=e.get("peers", False))
            proposed, self.decisions = detector.plan(self.doc, self.root)
            for e in proposed:
                try:
                    for scale in (1, 1.5):
                        emphasis_layout(e, scale, self.accents)
                except ValueError:
                    for row in self.decisions:
                        if row["frame"] == e["in"]:
                            row["decision"] = "review fit"
                    continue
                self.doc["events"].append(e)
            self.warnings = check_plan(self.doc)
        self.fps = self.doc["fps"]
        self.frames = self.doc["frames"]
        if height not in (720, 1080):
            raise ValueError("Use 720 for review or 1080 for delivery")
        self.height = height
        self.size = (height*16//9, height)
        self.s = height/720
        self.events = sorted(video_events(self.doc), key=lambda e: e.get("layer", 0))
        self.cache = {}

    def frame(self, n):
        """Straight-alpha RGBA overlay at absolute timeline frame n."""
        if not 0 <= n < self.frames:
            raise IndexError(n)
        z = Image.new("RGBA", self.size)
        active = [e for e in self.events if e["in"] <= n < e["out"]]
        focus = max((min(ease((n-e["in"])/self.fps/.18), ease((e["out"]-n)/self.fps/.18))
                     * {"card": .25, "compare": .36, "choice": .36, "steps": .36,
                        "verdict": .36, "metric": .52, "emphasis": .48}.get(e["kind"], 0)
                     for e in active if e.get("dim", True)), default=0)
        if focus:
            z = soft_focus(*self.size, any(e["kind"] == "card" for e in active)).copy()
            z.putalpha(z.getchannel("A").point(lambda a: a*focus))
        for e in active:
            a, b, kind = e["in"], e["out"], e["kind"]
            t, left = (n-a)/self.fps, (b-n)/self.fps
            if kind in ("open", "close"):
                brand(z, t, left-1/self.fps+1/60, self.s, kind == "close")
            elif kind == "guest":
                guest(z, e["name"], t, left, self.s)
            elif kind == "emphasis":
                layout = emphasis_layout(e, self.s, self.accents)
                for cue, (image, x, y) in zip(e["cues"], layout):
                    if n >= cue:
                        f = min(ease((n-cue+1)/self.fps/.14), ease(left/.20))
                        place(z, image, x, y, f)
            elif kind == "chapter":
                item = intro(e, self.height)
                j = round(t*60)
                if item.enter+1 <= j < item.enter+item.hold-1:
                    if a not in self.cache:
                        self.cache.clear()
                        self.cache[a] = chapter_module().overlay(item, j)
                    return self.cache[a].copy()
                return chapter_module().overlay(item, j)
            elif kind in ("card", "board"):
                path = self.root / self.doc["assets"][e["asset"]]
                card(z, path.resolve(), e, t, left, self.s, n, self.fps)
            elif kind == "spot":
                x, y, w, h = (round(u*self.s) for u in e["box"])
                if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > z.width or y+h > z.height:
                    raise ValueError("Invalid HUD box")
                rim(z, x+w/2, y+h/2, w, h, t, self.s, min(ease(t/.17), ease(left/.17)))
            else:
                if e.get("dim", True):
                    backdrop(z, self.s, e, t, left)
                caption(z, e, t, left, self.s)
        return z

    def spans(self):
        ranges = []
        for a, b in sorted((e["in"], e["out"]) for e in self.events):
            if ranges and a <= ranges[-1][1]:
                ranges[-1][1] = max(b, ranges[-1][1])
            else:
                ranges.append([a, b])
        return ranges

    def inspect(self):
        for row in self.decisions:
            print("Emphasis", row["frame"], row["decision"], row["lines"])
        for e in self.events:
            a, b = e["in"], e["out"]
            self.frame((a+b)//2)
            for hit in e.get("hits", []):
                self.frame(min(hit[1]-1, hit[0]+round(.25*self.fps)))
        for message in self.warnings:
            print("Review:", message)
        print("Plan checked. Review the actual composite and speech separately.")

    def export(self, folder, ffmpeg="ffmpeg"):
        self.inspect()
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=False)
        if self.decisions:
            (folder/"emphasis.json").write_text(json.dumps(self.decisions, indent=2), encoding="utf8")
        result = {"fps": self.fps, "frames": self.frames, "overlays": [], "audio": [], "cuts": []}
        for e in self.events:
            if e["kind"] != "chapter":
                continue
            item = intro(e, self.height)
            result["cuts"].append(e["in"]+math.floor(item.cut*self.fps/60+.5))
            if item.id == "02":
                continue
            data = chapter_module().effects(item)
            name = f"cue-{e['in']}.wav"
            with wave.open(str(folder/name), "wb") as f:
                f.setparams((2, 2, 48000, 0, "NONE", ""))
                f.writeframes(np.rint(np.clip(data, -1, 1)*32767).astype("<i2").tobytes())
            result["audio"].append({"file": name, "start_sample": e["in"]*(48000//self.fps)-2400})
        for a, b in self.spans():
            name = f"overlay-{a}-{b}.mov"
            cmd = [ffmpeg, "-v", "error", "-nostdin", "-f", "rawvideo", "-s",
                   "%dx%d" % self.size, "-pix_fmt", "rgba", "-framerate", str(self.fps),
                   "-i", "-", "-an", "-c:v", "qtrle", str(folder/name)]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
                for n in range(a, b):
                    p.stdin.write(self.frame(n).tobytes())
                p.stdin.close()
                if p.wait():
                    raise RuntimeError(name)
            result["overlays"].append({"file": name, "in": a, "out": b})
        (folder/"placement.json").write_text(json.dumps(result, indent=2), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify", "check", "render", "sample"])
    parser.add_argument("plan", nargs="?", type=Path)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--frame", type=int)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    if args.action == "verify":
        print(f"Verified {verify()} kit files")
        return
    if not args.plan:
        parser.error("Supply the local plan")
    movie = Film(args.plan, args.height)
    if args.action == "check":
        movie.inspect()
    elif args.action == "sample":
        if args.frame is None or not args.out:
            parser.error("Supply --frame N --out image.png")
        movie.frame(args.frame).save(args.out)
    else:
        if not args.out:
            parser.error("Supply --out and a fresh directory name")
        movie.export(args.out, args.ffmpeg)


if __name__ == "__main__":
    main()
