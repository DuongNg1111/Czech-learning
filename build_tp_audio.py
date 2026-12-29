import asyncio
from pathlib import Path
import edge_tts

from curriculum_data import TEST_SPECS

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


async def main(overwrite: bool = False):
    created = 0
    skipped = 0

    for t_idx, (_, _, _, raw_tasks, _, _) in enumerate(TEST_SPECS, start=1):
        for section, no, _, _, say, _ in raw_tasks:
            if section != "Poslech" or not say.strip():
                continue
            out = AUDIO_DIR / f"t{t_idx}_poslech_{no}.mp3"
            if out.exists() and out.stat().st_size > 0 and not overwrite:
                skipped += 1
                continue
            comm = edge_tts.Communicate(say.strip(), "cs-CZ-VlastaNeural")
            await comm.save(str(out))
            created += 1
            print(f"[ok] {out.name}")

    print(f"Done. created={created}, skipped={skipped}")


if __name__ == "__main__":
    asyncio.run(main())