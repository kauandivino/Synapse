"""Gera a narração (voz Thalita, edge-tts) frase a frase e o plano de tempo de cada cena (plano.json)."""

import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg

sys.path.insert(0, str(Path(__file__).parent))
from roteiro import GAP, RATE, SCENES, VOICE  # noqa: E402

OUT = Path(__file__).parent / "build" / "voz"
FF = imageio_ffmpeg.get_ffmpeg_exe()


async def synth(text: str, mp3: Path) -> None:
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(mp3))


def to_wav(mp3: Path, wav: Path) -> float:
    # Corta o silêncio do começo e do fim que a voz sintética traz.
    filt = "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse"
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(mp3), "-af", filt, "-ar", "48000", "-ac", "1", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        return w.getnframes() / w.getframerate()


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    plan = []
    total = 0.0
    for scene in SCENES:
        t = scene["lead"]
        lines = []
        for i, (spoken, caption) in enumerate(scene["lines"]):
            mp3 = OUT / f"{scene['id']}_{i}.mp3"
            wav = OUT / f"{scene['id']}_{i}.wav"
            if not wav.exists():
                await synth(spoken, mp3)
            dur = to_wav(mp3, wav)
            lines.append({"wav": str(wav), "start": round(t, 3), "dur": round(dur, 3), "caption": caption})
            t += dur + GAP
        narr_end = t - GAP
        dur = max(narr_end + scene["tail"], scene.get("min", 0))
        plan.append({"id": scene["id"], "dur": round(dur, 3), "lines": lines})
        total += dur
        print(f"{scene['id']:<13} {dur:5.2f}s")
    print(f"TOTAL {total:.2f}s")
    (OUT.parent / "plano.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")


asyncio.run(main())
