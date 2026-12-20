from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import sqlite3
import zipfile
from pathlib import Path
from typing import Optional

try:
    from PIL import Image
except ImportError:
    Image = None

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROMPTS = REPO_ROOT / "kurslar" / "deps_master" / "image_prompts.json"
MEDIA_IMAGES_DIR = REPO_ROOT / "kurslar" / "media" / "images"
MANIFEST_PATH = REPO_ROOT / "kurslar" / "media" / "media_manifest.json"
BACKUP_DIR = REPO_ROOT / "yedekler"
DB_PATH = REPO_ROOT / "v3" / "backend" / "englishbus_v3.db"

SUPPORTED_EXTS = {".webp", ".png", ".jpg", ".jpeg"}


def normalize_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def is_valid_webp(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def build_prompt_lookup(prompts_path: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    entries = json.loads(prompts_path.read_text(encoding="utf-8"))
    by_filename: dict[str, dict] = {}
    by_slug: dict[str, dict] = {}
    for item in entries:
        fname = item["filename"].strip()
        by_filename[fname.lower()] = item
        by_slug[Path(fname).stem.lower()] = item
        by_slug[normalize_key(item["word"])] = item
    return by_filename, by_slug


def iter_source_images(source: Path) -> list[tuple[str, bytes]]:
    items: list[tuple[str, bytes]] = []
    if source.is_file() and source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                name = Path(info.filename).name
                if name.startswith(".") or Path(name).suffix.lower() not in SUPPORTED_EXTS:
                    continue
                items.append((name, zf.read(info.filename)))
    elif source.is_dir():
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.suffix.lower() not in SUPPORTED_EXTS:
                continue
            items.append((path.name, path.read_bytes()))
    else:
        raise FileNotFoundError(f"Kaynak bulunamadi veya desteklenmiyor: {source}")
    return items


def convert_or_validate_webp(
    raw_bytes: bytes,
    src_name: str,
    target_size: int,
    quality: int,
) -> bytes:
    ext = Path(src_name).suffix.lower()
    if Image is None:
        if ext != ".webp":
            raise RuntimeError(
                f"Pillow (PIL) kurulu degil; '{src_name}' (.webp disi) donusturulemiyor. "
                "Lutfen 'v3/backend/.venv/bin/pip install pillow' calistirin veya Colab'dan .webp uretin."
            )
        if not is_valid_webp(raw_bytes):
            raise ValueError(f"Gecersiz WebP basligi: {src_name}")
        return raw_bytes

    with Image.open(io.BytesIO(raw_bytes)) as img:
        rgb = img.convert("RGB")
        if rgb.size != (target_size, target_size):
            rgb = rgb.resize((target_size, target_size), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="WEBP", quality=quality, method=6)
        return buf.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Colab'dan uretilen DEPS gorsellerini (.zip veya klasor) EnglishBus v3 medya havuzuna ve veritabanina baglar."
    )
    parser.add_argument("source", type=Path, help="Colab'dan indirilen .zip dosyasi veya gorsel klasoru")
    parser.add_argument(
        "--prompts",
        type=Path,
        default=DEFAULT_PROMPTS,
        help="image_prompts.json dosya yolu",
    )
    parser.add_argument("--size", type=int, default=640, help="Hedef kare piksel boyutu (varsayilan: 640)")
    parser.add_argument("--quality", type=int, default=88, help="WebP kalitesi (varsayilan: 88)")
    parser.add_argument("--dry-run", action="store_true", help="Dosya ve DB yazmadan test raporu goster")
    args = parser.parse_args()

    if not args.prompts.exists():
        raise FileNotFoundError(f"Prompt dosyasi bulunamadi: {args.prompts}")

    by_filename, by_slug = build_prompt_lookup(args.prompts)
    source_items = iter_source_images(args.source)
    if not source_items:
        print(f"Uyari: '{args.source}' icinde gorsel bulunamadi.")
        return 1

    matched: list[tuple[dict, bytes]] = []
    unmatched: list[str] = []

    for src_name, raw_bytes in source_items:
        low_name = src_name.lower()
        stem_slug = normalize_key(Path(src_name).stem)
        prompt_entry: Optional[dict] = by_filename.get(low_name) or by_slug.get(stem_slug)
        if prompt_entry is None:
            unmatched.append(src_name)
            continue
        webp_bytes = convert_or_validate_webp(raw_bytes, src_name, args.size, args.quality)
        matched.append((prompt_entry, webp_bytes))

    print(f"Taranan gorsel: {len(source_items)} | Eslesen: {len(matched)} | Eslesmeyen: {len(unmatched)}")
    if unmatched:
        print(f"Eslesmeyen ornekler (ilk 10): {unmatched[:10]}")

    if args.dry_run:
        print("[DRY-RUN] Disk veya veritabaninda hicbir degisiklik yapilmadi.")
        return 0

    MEDIA_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # Mandatory backup of media_manifest.json before editing
    if MANIFEST_PATH.exists():
        backup_manifest = BACKUP_DIR / "yedek_media_manifest.json"
        shutil.copy2(MANIFEST_PATH, backup_manifest)
        if not backup_manifest.exists():
            raise RuntimeError(f"Yedek olusturulamadi: {backup_manifest}")
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    else:
        manifest = {}

    word_to_url: dict[str, str] = {}
    for entry, webp_bytes in matched:
        target_name = entry["filename"]
        target_path = MEDIA_IMAGES_DIR / target_name
        target_path.write_bytes(webp_bytes)

        word_key = entry["word"].strip().lower()
        existing = manifest.get(word_key, {})
        manifest[word_key] = {
            "turkish": existing.get("turkish") or entry["turkish"],
            "image_file": target_name,
            "audio_en_file": existing.get("audio_en_file", ""),
            "audio_tr_file": existing.get("audio_tr_file", ""),
        }
        word_to_url[word_key] = f"/assets/media/images/{target_name}"

    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    updated_db_rows = 0
    if DB_PATH.exists() and word_to_url:
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute("SELECT id, english FROM words").fetchall()
            updates = []
            for wid, eng in rows:
                url = word_to_url.get((eng or "").strip().lower())
                if url:
                    updates.append((url, wid))
            if updates:
                conn.executemany("UPDATE words SET image_url = ? WHERE id = ?", updates)
                conn.commit()
                updated_db_rows = len(updates)

            print("\n=== GUNCEL KURS GORSEL KAPSAMI ===")
            summary = conn.execute(
                """
                SELECT c.name,
                       COUNT(w.id) AS total,
                       SUM(CASE WHEN w.image_url IS NOT NULL AND w.image_url != '' THEN 1 ELSE 0 END) AS with_img
                FROM courses c
                JOIN words w ON w.course_id = c.id
                GROUP BY c.id, c.name
                ORDER BY c.order_number ASC
                """
            ).fetchall()
            for cname, total, with_img in summary:
                pct = (with_img / total * 100.0) if total else 0.0
                print(f"  - {cname}: {with_img} / {total} (%{pct:.1f})")

    print(
        f"\nTamamlandi! {len(matched)} gorsel '{MEDIA_IMAGES_DIR}' altina aktarildi, "
        f"{updated_db_rows} veritabani kelimesi guncellendi."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
