import asyncio
from pathlib import Path
import edge_tts

from writing_dictation_data import WRITING_DICTATION_ITEMS

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

VOICE = "cs-CZ-VlastaNeural"


async def main(overwrite: bool = False) -> None:
    created = 0
    skipped = 0

    for item in WRITING_DICTATION_ITEMS:
        item_id = item["id"]
        transcript = (item.get("transcript") or "").strip()
        if not transcript:
            continue

        out_path = AUDIO_DIR / f"{item_id}.mp3"
        if out_path.exists() and out_path.stat().st_size > 0 and not overwrite:
            skipped += 1
            continue

        communicate = edge_tts.Communicate(transcript, VOICE)
        await communicate.save(str(out_path))
        created += 1
        print(f"[ok] {out_path.relative_to(BASE_DIR)}")

    print(f"Done. created={created}, skipped={skipped}")


if __name__ == "__main__":
    asyncio.run(main())