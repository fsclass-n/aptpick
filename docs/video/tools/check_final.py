"""최종 영상 검사: 장면별 음량(−35dB 초과), 길이, 프레임 밝기 급변(깜박임) 확인."""
import re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from video_scenes import SCENES
F = str(Path(__file__).resolve().parents[1] / "aptpick_final.mp4")
bad = 0
for sc in SCENES:
    r = subprocess.run(["ffmpeg", "-ss", str(sc["t0"] + 0.3), "-t", str(sc["dur"] - 0.6), "-i", F, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
    v = float(m.group(1)) if m else -99
    flag = "" if v > -35 else "  << 무음 의심"
    bad += bool(flag)
    print(f"{sc['id']} {v:6.1f} dB{flag}")
r = subprocess.run(["ffmpeg", "-i", F, "-an", "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"], capture_output=True, text=True)
y = [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stdout)]
spikes = [i for i in range(1, len(y) - 1) if (y[i] - y[i-1]) * (y[i] - y[i+1]) > 0 and min(abs(y[i] - y[i-1]), abs(y[i] - y[i+1])) > 4]
print("frames", len(y), "단일 프레임 밝기 튐:", len(spikes), [round(i / 30, 1) for i in spikes[:12]])
print("무음 장면:", bad)
