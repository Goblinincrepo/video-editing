"""Media helpers. CPU by default, with opt-in hardware encoding for reviews."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
from fractions import Fraction

VERSION = 2


def key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False) as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=2)
    os.replace(f.name, path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(args):
    p = subprocess.run(args, capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace")[-1600:])
    return p.stdout


def ff(*args):
    return run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-y",
                "-filter_threads", "1", "-filter_complex_threads", "1", *args])


def source(path, start=0):
    return ["-hwaccel", "none", "-threads", "1", "-ss", str(start), "-i", path]


def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_streams",
                           "-show_format", "-of", "json", path]))
    streams = data["streams"]
    v = next((s for s in streams if s["codec_type"] == "video"), {})
    a = next((s for s in streams if s["codec_type"] == "audio"), {})
    duration = float(data["format"].get("duration", 0))
    return dict(video=v, audio=a, tracks=[t for t in streams if t["codec_type"] == "audio"], duration=duration)


def pauses(path, dest):
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", *source(path),
                        "-map", "0:a:0", "-af", "silencedetect=n=-38dB:d=0.45",
                        "-f", "null", "-"], capture_output=True)
    log = p.stderr.decode(errors="replace")
    if p.returncode:
        raise ValueError(log[-1000:])
    starts = re.findall(r"silence_start: ([\d.e+-]+)", log)
    ends = re.findall(r"silence_end: ([\d.e+-]+)", log)
    save(dest, [dict(start=float(a), end=float(b)) for a,b in zip(starts, ends)])


def analyze(path, info, dest):
    # Stream 2 tiny luma frames per second. Movement is only a search hint.
    args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_threads", "1",
            *source(path), "-vf", "fps=2,scale=32:18,format=gray",
            "-an", "-f", "rawvideo", "-"]
    windows = []
    prev = None
    with tempfile.TemporaryFile() as log, subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=log) as proc:
        n = 0
        while frame := proc.stdout.read(576):
            if n % 10 == 0:
                windows.append(dict(start=n / 2, motion=0, changes=[]))
            if prev:
                delta = sum(abs(a-b) for a, b in zip(frame, prev)) / 576
                windows[-1]["motion"] += round(delta, 1)
                if delta > 35:
                    windows[-1]["changes"].append(n / 2)
            prev = frame
            n += 1
        proc.stdout.close()
        if proc.wait():
            log.seek(0)
            raise ValueError(log.read().decode(errors="replace")[-1000:])
    if not windows:
        raise ValueError("No sampled frames")
    for w in windows:
        w["end"] = min(info["duration"], w["start"] + 5)
    save(dest, windows)


def proxy(path, out):
    ff(*source(path), "-vf", "scale='min(640,iw)':-2", "-map", "0:v:0",
       "-map", "0:a:0?", "-c:v", "libx264", "-threads", "1", "-preset", "veryfast",
       "-crf", "26", "-c:a", "aac", out)


def studio_speech(model_dir):
    # Never execute a program supplied in a project or model folder.
    if os.name != "nt":
        return None
    speech = Path.home() / "AppData/Local/GoblinStudio/Speech"
    if model_dir.resolve() != speech.resolve():
        return None
    return speech / "whisper-cli.exe", speech / "ggml-base.en.bin"


def studio_words(report):
    for segment in report["transcription"]:
        word = None
        for token in segment["tokens"]:
            text = token["text"]
            if not text.strip() or re.fullmatch(r"\[_(?:.*?_|TT_\d+)\]", text):
                continue
            times = token["offsets"]
            if min(times["from"], times["to"]) < 0:
                raise ValueError("Whisper returned a token without timing")
            if word is None or text[0].isspace():
                if word is not None:
                    yield word
                word = dict(start=times["from"]/1000, word="")
            word["word"] += text.strip()
            word["end"] = times["to"]/1000
        if word is not None:
            yield word


def transcribe(path, model_dir, out):
    local = studio_speech(model_dir)
    if local:
        cli, model = local
        with tempfile.TemporaryDirectory(dir=out.parent) as directory:
            wav = Path(directory) / "speech.wav"
            ff(*source(path), "-map", "0:a:0", "-vn", "-ar", "16000",
               "-ac", "1", "-c:a", "pcm_s16le", wav)
            args = [cli, "-ng", "-t", "2", "-l", "en", "-np", "-m", model,
                    "-f", wav, "-ojf", "-of", wav]
            prompt = os.getenv("EDIT_VOCABULARY", "").strip()
            if prompt:
                args.extend(["--prompt", prompt])
            run(args)
            result = read(Path(str(wav) + ".json"))
            save(out, {"source_sha256": digest(path), "words": list(studio_words(result))})
        return
    from faster_whisper import WhisperModel
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8",
                         cpu_threads=2, local_files_only=True)
    segments, _ = model.transcribe(str(path), word_timestamps=True, vad_filter=False)
    save(out, {"source_sha256": digest(path), "words": [{"start": w.start, "end": w.end, "word": w.word}
                         for segment in segments for w in segment.words or []]})


def segment(row, paths, size, fps, dest):
    width, height = size
    frames = row["frames"]
    duration = frames / fps
    args = source(paths[row["video"]], row["in"])
    args += source(paths[row["audio"]], row["audio_in"])
    filters = [
        f"[0:v]setpts=PTS-STARTPTS,fps={fps},scale={width}:{height}:"
        f"force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"setsar=1,format=yuv420p,trim=end_frame={frames}[v0]",
        f"[1:a:{row['track']}]aresample=48000,aformat=channel_layouts=stereo,atrim=end_sample={frames*(48000//fps)},"
        "asetpts=PTS-STARTPTS[a]"]
    i = 0
    for layer in row.get("layers", []):
        args += source(paths[layer["asset"]], layer.get("in", 0))
        x, y, w = layer["box"]
        begin, end = layer["span"]
        enter, leave = layer.get("enter", 0), layer.get("exit", 0)
        if enter or leave:
            chain = f"setpts=PTS-STARTPTS,scale={w}:-2,format=rgba,"
            if paths[layer["asset"]].suffix.lower() == ".png":
                chain += f"loop=loop=-1:size=1:start=0,setpts=N/({fps}*TB),"
            chain += f"fps={fps},trim=end_frame={end-begin},"
            if enter:
                chain += f"fade=in:s=0:n={enter}:alpha=1,"
            if leave:
                chain += f"fade=out:s={end-begin-leave}:n={leave}:alpha=1,"
            filters.append(f"[{i+2}:v]{chain}setpts=PTS-STARTPTS+{begin}/{fps}/TB[l{i}]")
        else:
            filters.append(f"[{i+2}:v]setpts=PTS-STARTPTS+{begin}/{fps}/TB,"
                           f"scale={w}:-2,format=rgba[l{i}]")
        filters.append(f"[v{i}][l{i}]overlay={x}:{y}:enable='between(n,{begin},{end-1})'"
                       f":eof_action=repeat[v{i+1}]")
        i += 1
    ff(*args, "-filter_complex", ";".join(filters), "-map", f"[v{i}]", "-map", "[a]",
       "-t", str(duration), "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast",
       "-crf", "0", "-c:a", "pcm_s16le", dest)


def assemble(parts, dest, bitrate, encoder="libx264", fast=False):
    args = []
    for part in parts:
        args += source(part)
    inputs = "".join(f"[{i}:v][{i}:a]" for i in range(len(parts)))
    preset = ["-preset", "p5"] if encoder == "h264_nvenc" else (
        ["-preset", "veryfast"] if fast else [])
    ff(*args, "-filter_complex", inputs + f"concat=n={len(parts)}:v=1:a=1[v][a]",
       "-map", "[v]", "-map", "[a]", "-c:v", encoder, *preset, "-threads", "2",
       "-pix_fmt", "yuv420p", "-profile:v", "high", "-b:v", bitrate,
       "-c:a", "aac", "-b:a", "384k", "-movflags", "+faststart", dest)


def verify(path, frames, size, fps):
    data = probe(path)
    v, a = data["video"], data["audio"]
    if (v.get("codec_name") != "h264" or a.get("codec_name") != "aac"
            or [v["width"], v["height"]] != size or int(v["nb_frames"]) != frames
            or Fraction(v["avg_frame_rate"]) != fps
            or abs(float(a["duration"]) - frames/fps) > 1/fps):
        raise ValueError("Master failed codec, dimension, frame count, rate or audio duration check")
    ff(*source(path), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
