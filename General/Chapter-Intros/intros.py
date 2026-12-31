"""Goblin Inc chapter intros. Call Intro.frame() on RGB originals or export RGBA PNGs."""
import argparse
import io
import math
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# Stable IDs from Transition Study 02. All timing is in frames at 60 fps.
PRESETS = {
    "01": ("The Relay", (30, 171, 19), ("WHICH SETUP", "FITS YOUR GEAR?")),
    "02": ("Cold Cut", (14, 168, 13), ("WHICH SETUP", "FITS YOUR GEAR?")),
    "05": ("Split Screen", (27, 169, 21), ("WHICH SETUP", "FITS YOUR", "GEAR?")),
}
ITALIC = "BarlowCondensed-ExtraBoldItalic.ttf"
SEMI = "Barlow-SemiBold.ttf"
ANTON = "Anton.ttf"
IVORY, GOLD, INK = "#faf8f2", "#ffda48", "#100e1c"


def clamp(t):
    return min(1, max(0, t))


def ease(t, start=0, end=1):
    t = clamp((t - start) / (end - start))
    return t**3 * (10 + t * (6*t - 15))


def decel(t):
    return 1 - (1 - clamp(t))**3


def matte(values):
    return Image.fromarray(np.uint8(np.clip(values, 0, 1) * 255))


def load_mark(path):
    art = Image.open(path)
    if "A" not in art.getbands():
        art = art.convert("RGB")
        m = art.convert("L").point(lambda v: 255 if v > 24 else 0)
        if m.getpixel((0, 0)):
            raise ValueError("Supply a transparent mark or the original black-backed logo.")
        ImageDraw.floodfill(m, (0, 0), 128)
        art.putalpha(m.point(lambda v: 0 if v == 128 else 255))
    art = art.convert("RGBA")
    return art.crop(art.getbbox())


class Intro:
    def __init__(self, preset, fonts, logo=None, lines=None, height=1080, hold=None):
        self.id = preset
        self.name, (self.enter, base, self.exit), example = PRESETS[preset]
        self.lines = tuple(line.strip().upper() for line in (example if lines is None else lines))
        if len(self.lines) != len(example) or not all(self.lines):
            raise ValueError(f"{self.name} needs {len(example)} non-empty lines")
        words = len(" ".join(self.lines).split())
        required = max(90, math.ceil(30 + 27.6 * words - 1e-8))
        self.hold = max(base, required) if hold is None else hold
        if self.hold < required:
            raise ValueError(f"Allow at least {required} frames for reading")
        self.length = self.enter + self.hold + self.exit
        self.cut = round(.52 * self.enter)
        self.fonts = Path(fonts)
        if height not in (720, 1080, 1440, 2160):
            raise ValueError("Use a supported 16:9 height")
        self.s = height / 720
        self.size = (round(1280*self.s), height)
        if preset == "01":
            if not logo:
                raise ValueError("01 requires the supplied Goblin Inc logo")
            art = load_mark(logo)
            w = 129 * self.s
            self.mark = art.resize((round(w), round(w*art.height/art.width)), Image.Resampling.LANCZOS)
        w, h = self.size
        y, x = np.ogrid[:h, :w]
        if preset == "05":
            self.diagonal = (np.arange(w, dtype=np.float32)[None, :] +
                             .212 * (np.arange(h, dtype=np.float32)[:, None] - h/2))
        else:
            x, y = x/w, y/h
            if preset == "01":
                self.wash = matte(.76*np.exp(-((x-.42)/.58)**4 - ((y-.45)/.35)**4))
            else:
                self.wash = matte(.76*np.exp(-((x-.5)/.59)**4 - ((y-.5)/.33)**4) + .08)

    @lru_cache(maxsize=24)
    def glyphs(self, line, face, height, width, tracking, blur):
        # Measure cap bounds before placing the line. Preserve the approved example widths.
        ht = round(height * self.s)
        font = ImageFont.truetype(str(self.fonts / face), int(ht*4.25))
        pos = [font.getlength(line[:i+1]) - font.getlength(c) + i*tracking*3*self.s
               for i, c in enumerate(line)]
        mask = Image.new("L", (round(pos[-1]+font.getlength(line[-1])+ht*3), ht*7))
        draw = ImageDraw.Draw(mask)
        for i, c in enumerate(line):
            draw.text((round(pos[i]+ht), ht//2), c, font=font, fill=255)
        mask = mask.crop(mask.getbbox())
        box = (round(width*self.s), ht)
        if line not in PRESETS[self.id][2] and line != "GOBLIN INC":
            ratio = min(box[0]/mask.width, box[1]/mask.height)
            box = (max(1, round(mask.width*ratio)), max(1, round(mask.height*ratio)))
        mask = mask.resize(box, Image.Resampling.LANCZOS)
        shadow = None
        if blur:
            shadow = ImageOps.expand(mask, round(24*self.s)).filter(
                ImageFilter.GaussianBlur(blur*self.s))
        return mask, shadow

    def text(self, image, line, x, y, ht, width, face, color, alpha, blur=0, tracking=0):
        if alpha <= .001:
            return
        m, shadow = self.glyphs(line, face, ht, width, tracking, blur)
        x = round(x*self.s - (m.width/2 if self.id == "02" else 0))
        y = round(y*self.s + (round(ht*self.s)-m.height)/2)
        if shadow:
            paste(image, "#070511", x-round(24*self.s), y-round(21*self.s), shadow, alpha)
        paste(image, color, x, y, m, alpha)

    def draw(self, image, j):
        i = clamp(j/self.enter)
        o = clamp((self.length-j)/self.exit)
        if not i or not o:
            return
        a, b = self.lines[:2]
        fade = ease(o)
        if self.id == "01":
            p = min(ease(i, 0, .56), fade)
            paste(image, "#110b22", 0, 0, self.wash, p)
            x = 640 - 422*decel((i-.16)/.84) - 108*(1-fade)
            bar = ease(i, .39, .91)*fade
            l, t, w, h = [round(v*self.s) for v in (x+85, 361-87*bar, 4, 174*bar)]
            if h:
                image.paste(GOLD, (l, t, l+w, t+h))
            for r, (title, ht, width, col) in enumerate(((a, 66, 422, IVORY), (b, 95, 731, GOLD))):
                q = decel((i-.30-.09*r)/(.70-.09*r))
                alpha = ease(i, .53+.075*r, .86+.08*r)*fade
                self.text(image, title, 339+58*(1-q)-80*(1-fade), 267+r*88,
                          ht, width, ITALIC, col, alpha, 5)
            mask = self.mark.getchannel("A")
            image.paste(self.mark, (round((x-64.5)*self.s), round(354*self.s-self.mark.height*.5)),
                        mask if p >= 1 else mask.point(lambda v: v*p))
        elif self.id == "02":
            paste(image, "#090911", 0, 0, self.wash, min(ease(i, 0, .54), fade))
            if i < .98:
                image.paste(Image.blend(image, Image.new("RGB", self.size, "#080812"),
                                        .82*math.sin(math.pi*i)**3))
            if i >= .36:
                self.text(image, a, 640, 254+11*(1-decel((i-.36)/.64)), 57,
                          548, SEMI, IVORY, fade, 5, 4)
            if i >= .58:
                self.text(image, b, 640, 341, 120, 922, ANTON, IVORY, fade, 7)
        else:
            x = -130 + 744*ease(i, 0, .75) - 754*(1-ease(o, 0, .74))
            for extra, color in ((48, GOLD), (31, "#6033da"), (0, INK)):
                edge = (x+extra)*self.s
                if edge > -76.32*self.s-1:
                    image.paste(color, (0, 0, *self.size), matte(edge-self.diagonal+.5))
            alpha = ease(i, .52, .93)*ease(o, .59, 1)
            x = 85 - 88*(1-decel((i-.35)/.65)) - 180*(1-fade)
            self.text(image, a, x, 194, 60, 390, ITALIC, IVORY, alpha)
            self.text(image, b, x, 277, 91, 435, ITALIC, IVORY, alpha)
            self.text(image, self.lines[2], x, 392, 123, 381, ITALIC, GOLD, alpha)
            self.text(image, "GOBLIN INC", x+6, 138, 19, 182, SEMI, "#c4afff", alpha)

    def frame(self, source, n):
        """Return a new RGB frame. Only the graphics receive temporal sampling."""
        if source.mode != "RGB" or source.size != self.size:
            raise ValueError(f"Expected an RGB frame of size {self.size}")
        if n < 0 or n >= self.length:
            return source.copy()
        samples = 3 if self.id == "02" else 7
        if self.enter+1 <= n < self.enter+self.hold-1:
            samples = 1
        for k in range(samples):
            sample = source.copy()
            self.draw(sample, n+.52*((k+.5)/samples-.5))
            result = sample if k == 0 else Image.blend(result, sample, 1/(k+1))
        return result


def paste(image, color, x, y, mask, alpha):
    if alpha > 0:
        image.paste(color, (x, y, x+mask.width, y+mask.height),
                    mask if alpha >= 1 else mask.point(lambda v: v*alpha))


def effects(intro):
    """Optional stereo effects only, 48 kHz. Start this track three frames early."""
    rng = np.random.default_rng(int(intro.id)+802)
    start = .05
    snd = np.zeros(((intro.length+3)*800, 2), np.float32)

    def brush(x, seconds, gain, direction, width):
        n = round(seconds*48000)
        t = np.linspace(0, 1, n)
        dry = rng.normal(0, 1, n)
        noise = (np.convolve(dry, np.ones(width)/width, "same") -
                 np.convolve(dry, np.ones(170)/170, "same"))
        env = np.sin(math.pi*t**1.25)**2.8
        d = direction*(t-.5)
        at = round(48000*x)
        snd[at:at+n] += np.stack([1-d, 1+d], 1)*(env*noise*gain)[:, None]

    if intro.id == "01":
        brush(start-.04, intro.enter/69, .052, -1, 34)
        t = np.arange(9000)/48000
        at = round((start+intro.enter/105)*48000)
        pulse = .05*(np.sin(2*math.pi*(82*t+1.4*(1-np.exp(-185*t)))) +
                     .18*rng.normal(size=len(t))*np.exp(-400*t))*np.exp(-38*t)*(1-np.exp(-650*t))
        snd[at:at+len(t)] += pulse[:, None]
    elif intro.id == "05":
        brush(start-.04, intro.enter/69, .052, -1, 18)
        brush(start+(intro.enter+intro.hold)/60, intro.exit/65, .041, 1, 30)
    return snd


def overlay(intro, n):
    # Recover straight alpha from black and white passes through the RGB compositor.
    dark = np.asarray(intro.frame(Image.new("RGB", intro.size, "black"), n), dtype=np.float32)
    light = np.asarray(intro.frame(Image.new("RGB", intro.size, "white"), n), dtype=np.float32)
    alpha = np.clip(255 - (light-dark).mean(axis=2), 0, 255)
    data = np.empty((*alpha.shape, 4), np.uint8)
    data[:, :, :3] = np.clip(np.rint(dark*255/np.maximum(1, alpha[:, :, None])), 0, 255)
    data[:, :, 3] = np.rint(alpha)
    return Image.fromarray(data)


def export(intro, folder):
    folder.mkdir(parents=True, exist_ok=False)
    # The settled part is static. Encode it once and repeat for NLE image sequences.
    steady = None
    for n in range(intro.length):
        hold = intro.enter+1 <= n < intro.enter+intro.hold-1
        if not hold or steady is None:
            buffer = io.BytesIO()
            overlay(intro, n).save(buffer, "PNG", compress_level=2)
            frame = buffer.getvalue()
            if hold:
                steady = frame
        (folder / f"intro-{n:04}.png").write_bytes(steady if hold else frame)
    if intro.id != "02":
        with wave.open(str(folder / "fx-start-3-frames-early.wav"), "wb") as out:
            out.setparams((2, 2, 48000, 0, "NONE", ""))
            out.writeframes(np.rint(effects(intro)*32767).astype("<i2").tobytes())
    print(f"{intro.name} | {intro.length} frames at 60 fps | incoming shot at frame {intro.cut}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=PRESETS)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--logo", type=Path)
    parser.add_argument("--lines", nargs="+")
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--hold", type=int, help="Readable hold in frames")
    parser.add_argument("--out", type=Path, required=True, help="New directory")
    args = parser.parse_args()
    export(Intro(args.preset, args.fonts, args.logo, args.lines, args.height, args.hold), args.out)
