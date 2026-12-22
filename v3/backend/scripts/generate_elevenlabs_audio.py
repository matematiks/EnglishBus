from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
REPO_ROOT = BACKEND_DIR.parent.parent

for p in (str(SCRIPT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from import_deps_courses import clean_tr_for_tts  # noqa: E402

DEFAULT_VOICE_ID = "EXAVITQu4vr4xnSDxMaL"  # Sarah (American English, multilingual v2/turbo v2.5)
DEFAULT_MODEL_ID = "eleven_turbo_v2_5"
VALID_MP3_SYNC_PREFIXES = (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")


COURSE_CONFIGS = {
    "pre_a1": {
        "csv": REPO_ROOT / "kurslar" / "Pre_A1" / "deps_pre_a1.csv",
        "media_dir": REPO_ROOT / "kurslar" / "Pre_A1" / "media",
    },
}


def load_dotenv(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


def is_valid_mp3(data: bytes) -> bool:
    if len(data) <= 1000:
        return False
    return data.startswith(b"ID3") or data[:2] in VALID_MP3_SYNC_PREFIXES


def write_bytes_atomic(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".el_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as fp:
            fp.write(data)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


class FatalElevenLabsError(RuntimeError):
    pass


def synthesize_elevenlabs(
    text: str,
    lang: str,
    api_key: str,
    voice_id: str,
    model_id: str,
    max_retries: int = 4,
) -> tuple[bytes, Optional[str]]:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
    payload = json.dumps(
        {
            "text": text,
            "model_id": model_id,
            "language_code": lang,
            "voice_settings": {
                "stability": 0.60,
                "similarity_boost": 0.75,
            },
        }
    ).encode("utf-8")

    last_err: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
                char_cost = resp.headers.get("character-cost")
                if not is_valid_mp3(data):
                    raise ValueError(
                        f"Gecersiz MP3 yaniti (boyut={len(data)}, bas={data[:4]!r})"
                    )
                return data, char_cost
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8", errors="replace")[:400]
            last_err = RuntimeError(f"HTTP {exc.code}: {body_text}")
            if exc.code in (401, 402) or "quota_exceeded" in body_text.lower():
                raise FatalElevenLabsError(str(last_err)) from exc
            if exc.code == 429 or 500 <= exc.code < 600:
                delay = min(16.0, 1.5 * (2 ** (attempt - 1)))
                time.sleep(delay)
                continue
            raise last_err from exc
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                delay = min(10.0, 1.0 * (2 ** (attempt - 1)))
                time.sleep(delay)
                continue
            break

    raise RuntimeError(f"TTS basarisiz ({lang} '{text}'): {last_err}")


def build_jobs(course: str, force: bool) -> list[dict]:
    cfg = COURSE_CONFIGS[course]
    csv_path: Path = cfg["csv"]
    media_dir: Path = cfg["media_dir"]
    manifest_path = media_dir / "media_manifest.json"

    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV bulunamadi: {csv_path}")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"media_manifest.json bulunamadi: {manifest_path}")

    manifest_raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest = {k.strip().lower(): v for k, v in manifest_raw.items()}

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    jobs: list[dict] = []
    missing_manifest: list[str] = []

    for row in rows:
        word = row["word"].strip()
        turkish = row["turkish"].strip()
        entry = manifest.get(word.lower())
        if not entry:
            missing_manifest.append(word)
            continue

        en_file = (entry.get("audio_en_file") or "").strip()
        tr_file = (entry.get("audio_tr_file") or "").strip()
        if not en_file or not tr_file:
            missing_manifest.append(f"{word} (bos dosya adi)")
            continue

        en_path = media_dir / "ing_audio" / en_file
        tr_path = media_dir / "tr_audio" / tr_file
        tr_text = clean_tr_for_tts(word, turkish)

        if force or not (en_path.is_file() and en_path.stat().st_size > 1000):
            jobs.append(
                {
                    "lang": "en",
                    "word": word,
                    "text": word,
                    "target": en_path,
                }
            )
        if force or not (tr_path.is_file() and tr_path.stat().st_size > 1000):
            jobs.append(
                {
                    "lang": "tr",
                    "word": word,
                    "text": tr_text,
                    "target": tr_path,
                }
            )

    if missing_manifest:
        raise RuntimeError(
            f"media_manifest.json icinde eksik kayitlar ({len(missing_manifest)}): "
            + ", ".join(missing_manifest[:10])
        )

    return jobs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate English (US) and Turkish word audio files via ElevenLabs."
    )
    parser.add_argument("--course", default="pre_a1", choices=sorted(COURSE_CONFIGS.keys()))
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--force", action="store_true", help="Overwrite existing MP3 files.")
    args = parser.parse_args()

    load_dotenv(REPO_ROOT / ".env")
    load_dotenv(BACKEND_DIR / ".env")

    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        print("HATA: ELEVENLABS_API_KEY tanimli degil.", file=sys.stderr)
        return 1

    model_id = os.getenv("ELEVENLABS_MODEL_ID", DEFAULT_MODEL_ID).strip() or DEFAULT_MODEL_ID
    voice_en = os.getenv("ELEVENLABS_VOICE_ID_EN", DEFAULT_VOICE_ID).strip() or DEFAULT_VOICE_ID
    voice_tr = os.getenv("ELEVENLABS_VOICE_ID_TR", DEFAULT_VOICE_ID).strip() or DEFAULT_VOICE_ID

    jobs = build_jobs(args.course, force=args.force)
    en_total = sum(1 for j in jobs if j["lang"] == "en")
    tr_total = sum(1 for j in jobs if j["lang"] == "tr")
    print(
        f"Kurs={args.course} | model={model_id} | voice_en={voice_en} | voice_tr={voice_tr} | "
        f"toplam_is={len(jobs)} (EN={en_total}, TR={tr_total}) | concurrency={args.concurrency}"
    )

    if not jobs:
        print("Uretilecek dosya yok.")
        return 0

    stop_event = threading.Event()
    fatal_error: list[str] = []
    lock = threading.Lock()
    stats = {"en_ok": 0, "tr_ok": 0, "en_fail": 0, "tr_fail": 0, "char_cost": 0}
    failures: list[str] = []

    def run_job(job: dict) -> None:
        if stop_event.is_set():
            return
        lang = job["lang"]
        voice_id = voice_en if lang == "en" else voice_tr
        try:
            data, char_cost = synthesize_elevenlabs(
                text=job["text"],
                lang=lang,
                api_key=api_key,
                voice_id=voice_id,
                model_id=model_id,
            )
            write_bytes_atomic(job["target"], data)
            with lock:
                stats[f"{lang}_ok"] += 1
                if char_cost and char_cost.isdigit():
                    stats["char_cost"] += int(char_cost)
                done = stats["en_ok"] + stats["tr_ok"] + stats["en_fail"] + stats["tr_fail"]
                if done % 50 == 0 or done == len(jobs):
                    print(
                        f"  ilerleme: {done}/{len(jobs)} "
                        f"(EN={stats['en_ok']}/{en_total}, TR={stats['tr_ok']}/{tr_total}, "
                        f"fail={stats['en_fail'] + stats['tr_fail']}, cost={stats['char_cost']})",
                        flush=True,
                    )
        except FatalElevenLabsError as exc:
            with lock:
                stats[f"{lang}_fail"] += 1
                if not fatal_error:
                    fatal_error.append(str(exc))
                failures.append(f"[{lang}] {job['word']} ({job['target'].name}): {exc}")
            stop_event.set()
        except Exception as exc:
            with lock:
                stats[f"{lang}_fail"] += 1
                failures.append(f"[{lang}] {job['word']} ({job['target'].name}): {exc}")

    t0 = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
        futures = [pool.submit(run_job, job) for job in jobs]
        concurrent.futures.wait(futures)

    elapsed = time.monotonic() - t0
    print(
        f"TAMAMLANDI ({elapsed:.1f}s) | EN={stats['en_ok']}/{en_total} | TR={stats['tr_ok']}/{tr_total} | "
        f"hata={stats['en_fail'] + stats['tr_fail']} | toplam_kredi_maliyeti={stats['char_cost']}"
    )

    if fatal_error:
        print(f"KRITIK HATA (durduruldu): {fatal_error[0]}", file=sys.stderr)
    if failures:
        print("Basarisiz dosyalar:", file=sys.stderr)
        for line in failures[:20]:
            print(f"  - {line}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
