#!/usr/bin/env python3
"""Offline media checks: probe, full decode, optional independent SRT. No upload."""
import argparse
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

TIME = re.compile(r"^(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2,}):(\d{2}):(\d{2})[,.](\d{3})(?:\s+.*)?$")
def seconds(parts):
    h, m, s, ms = map(int, parts)
    if m >= 60 or s >= 60: raise ValueError("Invalid SRT timestamp")
    return h * 3600 + m * 60 + s + ms / 1000.0

def parse_srt(text):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r\n","\n")):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isdigit():
            raise ValueError("SRT cue missing index/times/text")
        m = TIME.match(lines[1].strip())
        if not m or not any(l.strip() for l in lines[2:]):
            raise ValueError("Invalid SRT cue")
        a, b = seconds(m.groups()[:4]), seconds(m.groups()[4:])
        if b <= a or (cues and a < cues[-1][1] - 1e-7):
            raise ValueError("SRT cues overlap or have reversed/zero duration")
        cues.append((a,b))
    if not cues: raise ValueError("Empty SRT")
    return cues

def get_float(v):
    try: return float(v)
    except (ValueError, TypeError): return None

def probe(file):
    result = subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(file)],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)

def run(file, width=None, height=None, fps=None, duration=None, tolerance=.12, srt=None, allow_silent=False):
    issues = []
    data = probe(file)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    d = get_float(data.get("format", {}).get("duration"))
    if video is None: issues.append("no moving video stream")
    else:
        for name, expected in (("width",width), ("height",height)):
            if expected is not None and video.get(name) != expected:
                issues.append(f"{name}: {video.get(name)} != {expected}")
        if fps is not None:
            try:
                actual = float(Fraction(video.get("avg_frame_rate","0/0")))
                if abs(actual-fps) > .1: issues.append(f"fps: {actual:.4f} != {fps}")
            except (ValueError, ZeroDivisionError): issues.append("cannot determine fps")
        # If container reports a reliable frame count, compare expected CFR frames.
        frames = get_float(video.get("nb_frames"))
        if duration is not None and fps is not None and frames is not None:
            if abs(frames - duration * fps) > max(2, tolerance*fps):
                issues.append(f"reported frame count {frames} differs from duration*fps {duration*fps:.2f}")
    if not allow_silent and not audio: issues.append("no audio stream; use --allow-silent only for authorized silent output")
    if d is None: issues.append("cannot determine duration")
    elif duration is not None and abs(d-duration) > tolerance:
        issues.append(f"duration {d:.3f}s != {duration:.3f}s (tolerance: {tolerance}s)")
    if srt:
        cues = parse_srt(srt.read_text(encoding="utf-8-sig"))
        if d is not None and cues[-1][1] > d+tolerance: issues.append("last subtitle extends beyond media")
        print(f"SRT: {len(cues)} cues, {cues[0][0]:.3f}s .. {cues[-1][1]:.3f}s")
    # Decode all audio/video tracks rather than inspecting the container header only.
    result = subprocess.run(["ffmpeg","-hide_banner","-v","error","-xerror","-i",str(file),
                             "-map","0:v?","-map","0:a?","-f","null","-"],
                            capture_output=True, text=True)
    if result.returncode:
        issues.append("full decode failed: " + result.stderr.strip()[:500])
    summary = {"file":file.name, "duration":d, "width":video.get("width") if video else None,
               "height":video.get("height") if video else None,
               "avg_frame_rate":video.get("avg_frame_rate") if video else None,
               "reported_frames":video.get("nb_frames") if video else None,
               "audio_streams":len(audio), "full_decode_pass":result.returncode == 0, "issues":issues}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return not issues

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--width",type=int); p.add_argument("--height",type=int)
    p.add_argument("--fps",type=float); p.add_argument("--duration",type=float)
    p.add_argument("--tolerance",type=float,default=.12)
    p.add_argument("--srt",type=Path)
    p.add_argument("--allow-silent",action="store_true")
    a = p.parse_args()
    try:
        okay = run(a.file,a.width,a.height,a.fps,a.duration,a.tolerance,a.srt,a.allow_silent)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        p.exit(2, f"ERROR: {e}\n")
    print("Manual visual/audio/content/rights review remains required.")
    return not okay

if __name__ == "__main__":
    raise SystemExit(main())
