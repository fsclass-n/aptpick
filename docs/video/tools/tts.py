"""장면별 내레이션 합성 (edge-tts, 여성 신경망 음성). 문장 단위 합성 + 문장 사이 쉼 + 목소리 보정.

실행: .venv/Scripts/python docs/video/tools/tts.py [장면ID ...]
결과: docs/video/work/tts/<ID>.wav (48kHz 스테레오), work/tts/timings.json (문장별 시작·끝, 자막용)
"""
import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).parent))
from video_scenes import SCENES  # noqa: E402

VOICE = "ko-KR-SunHiNeural"
BASE_RATE = -4  # %
GAP = 0.35  # 문장 사이 쉼(초)
LEAD = 0.3  # 장면 시작 후 첫 문장까지
TAIL = 0.6  # 장면 끝 여유
LEADS = {"D02": 2.0, "D16": 3.5}  # 화면 동작이 늦게 시작하는 장면은 첫 문장을 늦춘다
EXTRA_GAP = {"D04": {1: 3.0}, "D11": {1: 9.0}, "D15": {1: 4.0}}  # {장면: {문장 번호: 앞에 더할 쉼(초)}}
WORK = Path(__file__).resolve().parents[1] / "work"
OUT = WORK / "tts"
CACHE = WORK / "tts_cache"
SR = 48000
FILTER = "highpass=f=100,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,equalizer=f=3500:t=q:w=1.2:g=2,aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo"


def run(*a):
    subprocess.run(a, check=True, capture_output=True)


def dur(path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


async def synth(text: str, rate: int, path: Path):
    mp3 = path.with_suffix(".mp3")
    await edge_tts.Communicate(text, VOICE, rate=f"{rate:+d}%").save(str(mp3))
    run("ffmpeg", "-y", "-i", str(mp3), "-af", FILTER, "-ar", str(SR), "-ac", "2", str(path))
    mp3.unlink()


def build(scene, rate):
    parts = []
    for i, s in enumerate(scene["say"]):
        p = CACHE / f"{scene['id']}_{i}_{rate}.wav"
        if not p.exists():
            asyncio.run(synth(s, rate, p))
        parts.append(p)
    return parts


def mix(scene, parts):
    out = OUT / f"{scene['id']}.wav"
    lead = LEADS.get(scene["id"], LEAD)
    t, timings = lead, []
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"\0" * int(SR * LEAD) * 4)
        for i, p in enumerate(parts):
            with wave.open(str(p)) as r:
                frames = r.readframes(r.getnframes())
            d = len(frames) / 4 / SR
            extra = EXTRA_GAP.get(scene["id"], {}).get(i, 0) if i else 0
            if extra:
                w.writeframes(b"\0" * int(SR * extra) * 4)
                t += extra
            w.writeframes(frames)
            timings.append((round(t, 2), round(t + d, 2), scene["say"][i]))
            t += d
            if i < len(parts) - 1:
                w.writeframes(b"\0" * int(SR * GAP) * 4)
                t += GAP
        total = scene["dur"]
        pad = max(0, int(SR * (total - t)))
        w.writeframes(b"\0" * pad * 4)
    return t, timings


def main():
    OUT.mkdir(parents=True, exist_ok=True); CACHE.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    tj = json.loads((OUT / "timings.json").read_text(encoding="utf-8")) if (OUT / "timings.json").exists() else {}
    for sc in SCENES:
        if only and sc["id"] not in only:
            continue
        for rate in range(BASE_RATE, 13, 2):
            parts = build(sc, rate)
            speech = LEADS.get(sc["id"], LEAD) + sum(dur(p) for p in parts) + GAP * (len(parts) - 1) + sum(EXTRA_GAP.get(sc["id"], {}).values())
            if speech <= sc["dur"] - TAIL:
                break
        end, timings = mix(sc, parts)
        ok = "OK " if end <= sc["dur"] - TAIL + 0.01 else "LONG"
        print(f"{ok} {sc['id']} {end:5.1f}/{sc['dur']:>2}s rate {rate:+d}%")
        tj[sc["id"]] = timings
    (OUT / "timings.json").write_text(json.dumps(tj, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
