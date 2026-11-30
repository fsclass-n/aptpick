"""본편(aptpick_final.mp4)의 실제 구간 7개만 이어 붙여 3분 하이라이트(180초)를 만든다. 새 촬영·가상 화면 없음.

실행: .venv/Scripts/python docs/video/tools/make_highlight.py   (compose.py 로 본편을 만든 뒤)
출력: aptpick_highlight_3min.mp4 · highlight-thumbnail.png · aptpick_final.vtt
"""
import subprocess
from pathlib import Path

VID = Path(__file__).resolve().parents[1]
WORK = VID / "work" / "hl"
FINAL = VID / "aptpick_final.mp4"
SEGS = [(0, 12), (232, 63), (295, 35), (386, 10), (419, 16), (475, 25), (575, 19)]  # (본편 시작초, 길이초)


def sh(*a, cwd=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"FAILED: {' '.join(map(str, a))[:160]}\n{r.stderr[-1200:]}")


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    assert sum(d for _, d in SEGS) == 180
    for i, (ss, d) in enumerate(SEGS, 1):
        vf = f"fade=in:0:9,fade=out:st={d - 0.3}:d=0.3,scale=1280:720,fps=30"
        af = f"afade=in:d=0.3,afade=out:st={d - 0.3}:d=0.3"
        sh("ffmpeg", "-y", "-ss", ss, "-t", d, "-i", FINAL, "-vf", vf, "-af", af, "-r", 30, "-c:v", "libx264", "-crf", 22, "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-ar", 48000, "-ac", 2, WORK / f"p{i}.mp4")
    (WORK / "list.txt").write_text("".join(f"file 'p{i}.mp4'\n" for i in range(1, len(SEGS) + 1)), encoding="utf-8")
    sh("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", WORK / "list.txt", "-c", "copy", "-movflags", "+faststart", VID / "aptpick_highlight_3min.mp4")
    sh("ffmpeg", "-y", "-ss", 260, "-i", FINAL, "-frames:v", 1, "-vf", "scale=1280:-2", VID / "highlight-thumbnail.png")
    sh("ffmpeg", "-y", "-i", VID / "aptpick_final.srt", VID / "aptpick_final.vtt")
    print("done", round((VID / "aptpick_highlight_3min.mp4").stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
