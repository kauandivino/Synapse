"""Monta o MP4 final: quadros da gravação (30 fps), narração posicionada no início real de cada cena e trilha suave
gerada aqui mesmo (sem direitos de terceiros)."""

import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
OUT = HERE.parent / "ROSA_video_demonstracao.mp4"
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000

log = json.loads((BUILD / "gravacao.json").read_text(encoding="utf-8"))
plan = {s["id"]: s for s in json.loads((BUILD / "plano.json").read_text(encoding="utf-8"))}
t0 = log["t_start"]
cuts = log.get("cuts", [])


def v(t: float) -> float:
    """Tempo real da gravação (s desde o início) → tempo do vídeo, sem os intervalos cortados."""
    return t - sum(min(max(t - a, 0), b - a) for a, b in cuts)


total = v(log["t_end"])

# ---------------------------------------------------------------- vídeo
frames = log["frames"]
first = max(i for i, ts in enumerate(frames) if ts <= t0) if frames[0] <= t0 else 0
lines = []
for i in range(first, len(frames)):
    a = v(max(frames[i], t0) - t0)
    b = v(frames[i + 1] - t0) if i + 1 < len(frames) else total
    b = min(b, total)
    if b <= a:
        continue
    lines.append(f"file 'quadros/{i:05d}.jpg'\nduration {b - a:.4f}")
lines.append(f"file 'quadros/{len(frames) - 1:05d}.jpg'")
(BUILD / "quadros.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
video = BUILD / "video_mudo.mp4"
subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(BUILD / "quadros.txt"),
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-t", f"{total:.3f}", str(video)], check=True)

# ---------------------------------------------------------------- narração
n = int(total * SR) + SR
voice = np.zeros(n, dtype=np.float32)
for sc in log["scenes"]:
    for ln in plan[sc["id"]]["lines"]:
        with wave.open(ln["wav"]) as w:
            data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        start = int((v(sc["start"]) + ln["start"]) * SR)
        end = min(n, start + len(data))
        voice[start:end] += data[: end - start]
peak = np.abs(voice).max()
voice *= 0.89 / peak

# ---------------------------------------------------------------- trilha (pad suave + arpejo discreto)
t = np.arange(n) / SR
music = np.zeros(n, dtype=np.float32)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Lá menor, Fá, Dó, Sol
bar = 4.0
for k in range(int(total / bar) + 2):
    chord = prog[k % 4]
    s, e = int(k * bar * SR), min(n, int((k + 1.25) * bar * SR))
    if s >= n:
        break
    tt = np.arange(e - s) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (bar * 1.25 - tt) / 1.2))
    for m in chord:
        for det in (-0.12, 0.12):
            f = hz(m) * 2 ** (det / 12)
            music[s:e] += (0.05 * np.sin(2 * np.pi * f * tt) + 0.012 * np.sin(2 * np.pi * 2 * f * tt)) * env
    for j, m in enumerate(chord + [chord[1] + 12]):  # arpejo
        ps = s + int(j * bar / 4 * SR)
        pe = min(n, ps + int(2.5 * SR))
        if ps >= n:
            continue
        pt = np.arange(pe - ps) / SR
        f = hz(m + 12)
        music[ps:pe] += 0.035 * np.sin(2 * np.pi * f * pt) * np.exp(-pt * 2.2) * np.minimum(1, pt / 0.01)
# eco simples para dar ar
for d, g in ((0.23, 0.35), (0.47, 0.2)):
    k = int(d * SR)
    music[k:] += g * music[:-k]
music /= np.abs(music).max()
fade = np.minimum(1, t / 2.0) * np.minimum(1, np.maximum(0, (total - t) / 2.5))
# abaixa a trilha enquanto a voz fala (ducking suave)
env = np.convolve(np.abs(voice), np.ones(SR // 5) / (SR // 5), mode="same")
duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
mix = voice + music * fade * duck * 0.16
mix = np.clip(mix, -1, 1)
with wave.open(str(BUILD / "audio.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())

subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(video), "-i", str(BUILD / "audio.wav"),
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
print(OUT, f"{total:.2f}s", f"{OUT.stat().st_size / 1e6:.1f} MB")
