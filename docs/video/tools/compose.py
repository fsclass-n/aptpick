"""장면별 클립 생성 → 이어 붙이기 → 내레이션·자막·라벨 합성 → 2-pass 인코딩 → 하이라이트·썸네일·SRT.

실행: .venv/Scripts/python docs/video/tools/compose.py [--rebuild]
입력: work/slides/슬라이드N.PNG, work/rec/*.webm + marks.json, work/tts/*.wav + timings.json
출력: docs/video/aptpick_final.mp4 · aptpick_final.srt · aptpick_highlight.mp4 · video-thumbnail.png
모든 클립은 정확히 (초 × 30) 프레임으로 자르고 30fps 로 통일한다.
"""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from video_scenes import FPS, SCENES, TOTAL  # noqa: E402

VID = Path(__file__).resolve().parents[1]
WORK = VID / "work"
CLIPS = WORK / "clips"
FONTS = WORK / "fonts"
FADE = 0.5  # 슬라이드 ↔ 시연 전환 크로스페이드(초)
VENC = ["-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def sh(*a, cwd=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"FAILED: {' '.join(map(str, a))[:200]}\n{r.stderr[-1500:]}")
    return r


def clip_slide(sc):
    out = CLIPS / f"{sc['id']}.mp4"
    img = WORK / "slides" / f"슬라이드{sc['slide']}.PNG"
    n = int(sc["dur"] * FPS)
    zin = sc["slide"] % 2 == 0
    z = f"1+0.045*on/{n}" if zin else f"1.045-0.045*on/{n}"
    vf = f"scale=3840:2160,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps={FPS},format=yuv420p"
    sh("ffmpeg", "-y", "-i", img, "-frames:v", n, "-vf", vf, *VENC, "-an", out)
    return out


def clip_rec(sc, marks):
    out = CLIPS / f"{sc['id']}.mp4"
    src = WORK / "rec" / ("main.webm" if sc["id"] < "D17" else f"{sc['id']}.webm")
    ss = marks[sc["id"]]
    n = int(sc["dur"] * FPS)
    sh("ffmpeg", "-y", "-ss", ss, "-i", src, "-frames:v", n, "-vf", f"fps={FPS},scale=1920:1080,format=yuv420p,tpad=stop_mode=clone:stop_duration=3", *VENC, "-an", out)
    return out


def concat(paths, out):
    lst = CLIPS / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in paths), encoding="utf-8")
    sh("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out)


def ass_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def wrap(text, n=34):
    out, line = [], ""
    for w in text.split(" "):
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    out.append(line)
    return "\\N".join(out)


def build_ass(timings):
    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Sub,Malgun Gothic,40,&H00FFFFFF,&H000000FF,&H00000000,&HB0000000,1,0,0,0,100,100,0,0,3,3,0,2,60,60,34,1
Style: Tag,Malgun Gothic,34,&H00FFFFFF,&H000000FF,&H003A65C2,&HFF3A65C2,1,0,0,0,100,100,0,0,3,10,0,8,60,60,70,1
Style: LabelDemo,Malgun Gothic,28,&H00FFFFFF,&H000000FF,&H00262218,&HFF262218,1,0,0,0,100,100,0,0,3,8,0,1,40,40,40,1
Style: LabelSlide,Malgun Gothic,28,&H00FFFFFF,&H000000FF,&H00262218,&HFF262218,1,0,0,0,100,100,0,0,3,8,0,7,40,40,36,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev, srt, idx = [], [], 1
    for sc in SCENES:
        t0, t1 = sc["t0"], sc["t1"]
        style = "LabelSlide" if sc["kind"] == "slide" else "LabelDemo"
        ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},{style},,0,0,0,,{sc['label']}")
        for a, b, text in timings.get(sc["id"], []):
            s, e = t0 + a, t0 + b + 0.25
            ev.append(f"Dialogue: 1,{ass_time(s)},{ass_time(e)},Sub,,0,0,0,,{wrap(text)}")
            srt.append(f"{idx}\n{srt_time(s)} --> {srt_time(e)}\n{wrap(text).replace(chr(92) + 'N', chr(10))}\n")
            idx += 1
        for a, b, text in sc["tags"]:
            ev.append(f"Dialogue: 2,{ass_time(t0 + a)},{ass_time(t0 + b)},Tag,,0,0,0,,{text}")
    return hdr + "\n".join(ev) + "\n", "\n".join(srt)


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def audio_track():
    out = WORK / "narration.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
        for sc in SCENES:
            with wave.open(str(WORK / "tts" / f"{sc['id']}.wav")) as r:
                data = r.readframes(r.getnframes())
            need = int(sc["dur"] * 48000) * 4
            w.writeframes(data[:need].ljust(need, b"\0"))
    return out


def main():
    rebuild = "--rebuild" in sys.argv
    CLIPS.mkdir(parents=True, exist_ok=True)
    FONTS.mkdir(exist_ok=True)
    shutil.copy("C:/Windows/Fonts/malgunbd.ttf", FONTS / "malgunbd.ttf")
    shutil.copy("C:/Windows/Fonts/malgun.ttf", FONTS / "malgun.ttf")
    marks = json.loads((WORK / "rec" / "marks.json").read_text())
    timings = json.loads((WORK / "tts" / "timings.json").read_text(encoding="utf-8"))
    paths = []
    for sc in SCENES:
        p = CLIPS / f"{sc['id']}.mp4"
        if rebuild or not p.exists():
            p = clip_slide(sc) if sc["kind"] == "slide" else clip_rec(sc, marks)
        paths.append(p)
    concat(paths, WORK / "video_raw.mp4")

    ass, srt = build_ass(timings)
    (WORK / "sub.ass").write_text(ass, encoding="utf-8-sig")
    (VID / "aptpick_final.srt").write_text(srt, encoding="utf-8")
    narr = audio_track()
    master_aud = WORK / "narration_norm.wav"
    sh("ffmpeg", "-y", "-i", narr, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", 48000, "-ac", 2, master_aud)

    master = WORK / "master.mp4"
    sh("ffmpeg", "-y", "-i", "video_raw.mp4", "-i", "narration_norm.wav", "-vf", "ass=sub.ass:fontsdir=fonts,format=yuv420p",
       "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-r", FPS, "-c:a", "pcm_s16le", "-t", TOTAL, "master.mp4", cwd=WORK)

    x264 = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-b:v", "1100k", "-maxrate", "3000k", "-bufsize", "6000k",
            "-x264-params", "keyint=150:min-keyint=30"]
    sh("ffmpeg", "-y", "-i", "master.mp4", *x264, "-pass", 1, "-an", "-f", "mp4", "NUL", cwd=WORK)
    sh("ffmpeg", "-y", "-i", "master.mp4", *x264, "-pass", 2, "-c:a", "aac", "-b:a", "160k", "-ar", 48000, "-ac", 2,
       "-metadata:s:a:0", "language=kor", "-movflags", "+faststart", str(VID / "aptpick_final.mp4"), cwd=WORK)
    final = VID / "aptpick_final.mp4"
    sh("ffmpeg", "-y", "-ss", "235", "-t", "60", "-i", final, "-vf", "scale=1280:-2", "-c:v", "libx264", "-b:v", "1000k", "-maxrate", "2000k", "-bufsize", "4000k",
       "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", VID / "aptpick_highlight.mp4")
    sh("ffmpeg", "-y", "-ss", "260", "-i", final, "-frames:v", 1, VID / "video-thumbnail.png")
    print("done", round(final.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
