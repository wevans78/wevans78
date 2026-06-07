#!/usr/bin/env python3
"""
Patient photo organiser
-----------------------
Walks through image files in a source folder, asks you for each photo:
  - The patient's NHS number
  - The pedigree/family folder name

Then copies the renamed file into:
  <output_dir>/<pedigree_name>/<NHS_number>_<sequence>.<ext>

Usage:
  python3 organise_patient_photos.py

You will be prompted for source and output folders on first run,
or you can pass them as arguments:
  python3 organise_patient_photos.py --source ./photos --output ./organised
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".heic", ".webp"}

NHS_RE = re.compile(r"^\d{3}[\s-]?\d{3}[\s-]?\d{4}$")


def normalise_nhs(raw: str) -> str:
    """Strip spaces/dashes and return 10-digit string, e.g. '1234567890'."""
    return re.sub(r"[\s\-]", "", raw)


def validate_nhs(raw: str) -> bool:
    return bool(NHS_RE.match(raw.strip()))


def find_images(folder: Path) -> list[Path]:
    files = sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    return files


def ask(prompt: str, allow_skip: bool = False) -> str:
    suffix = " [s=skip, q=quit]: " if allow_skip else " [q=quit]: "
    while True:
        val = input(prompt + suffix).strip()
        if val.lower() == "q":
            print("Quitting.")
            sys.exit(0)
        if allow_skip and val.lower() == "s":
            return ""
        if val:
            return val
        print("  Please enter a value.")


def get_nhs_number() -> str:
    while True:
        raw = ask("  NHS number (10 digits, spaces/dashes OK)")
        if validate_nhs(raw):
            return normalise_nhs(raw)
        print("  Invalid NHS number — must be 10 digits (e.g. 943 476 5919).")


def get_pedigree(last_pedigree: str) -> str:
    prompt = f"  Pedigree/family folder name"
    if last_pedigree:
        prompt += f" [Enter = keep '{last_pedigree}']"
    while True:
        val = input(prompt + " [q=quit]: ").strip()
        if val.lower() == "q":
            print("Quitting.")
            sys.exit(0)
        if val == "" and last_pedigree:
            return last_pedigree
        # Sanitise: replace characters that are problematic in folder names
        safe = re.sub(r'[\\/:*?"<>|]', "_", val)
        if safe:
            return safe
        print("  Please enter a folder name.")


def main():
    parser = argparse.ArgumentParser(description="Organise patient photos by NHS number and pedigree.")
    parser.add_argument("--source", help="Folder containing unorganised photos")
    parser.add_argument("--output", help="Destination root folder")
    args = parser.parse_args()

    source_str = args.source or input("Source folder (where your photos are): ").strip()
    output_str = args.output or input("Output folder (where to put organised photos): ").strip()

    source = Path(source_str).expanduser().resolve()
    output = Path(output_str).expanduser().resolve()

    if not source.is_dir():
        print(f"Error: source folder not found: {source}")
        sys.exit(1)

    images = find_images(source)
    if not images:
        print(f"No image files found in {source}")
        sys.exit(0)

    print(f"\nFound {len(images)} image(s) in {source}")
    print("For each photo you will be asked for the NHS number and pedigree folder.")
    print("Type 's' to skip a photo, 'q' to quit at any prompt.\n")

    # Track how many photos each NHS number already has (to avoid name collisions)
    nhs_count: dict[str, int] = {}
    last_pedigree = ""
    processed = 0
    skipped = 0

    for i, img in enumerate(images, 1):
        print(f"[{i}/{len(images)}] {img.name}")

        # Quick preview hint (file size)
        size_kb = img.stat().st_size // 1024
        print(f"  Size: {size_kb} KB")

        nhs = ask("  NHS number (10 digits) or 's' to skip", allow_skip=True)
        if nhs == "":
            print("  Skipped.\n")
            skipped += 1
            continue
        while not validate_nhs(nhs):
            print("  Invalid NHS number — must be 10 digits (e.g. 943 476 5919).")
            nhs = ask("  NHS number (10 digits) or 's' to skip", allow_skip=True)
            if nhs == "":
                break
        if nhs == "":
            print("  Skipped.\n")
            skipped += 1
            continue
        nhs = normalise_nhs(nhs)

        pedigree = get_pedigree(last_pedigree)
        last_pedigree = pedigree

        # Build destination path
        dest_dir = output / pedigree
        dest_dir.mkdir(parents=True, exist_ok=True)

        seq = nhs_count.get(nhs, 0) + 1
        nhs_count[nhs] = seq
        suffix = img.suffix.lower()
        if seq == 1:
            dest_name = f"{nhs}{suffix}"
        else:
            dest_name = f"{nhs}_{seq}{suffix}"

        dest = dest_dir / dest_name

        # Avoid accidental overwrite
        if dest.exists():
            counter = seq + 1
            while dest.exists():
                dest = dest_dir / f"{nhs}_{counter}{suffix}"
                counter += 1

        shutil.copy2(img, dest)
        print(f"  -> {dest.relative_to(output.parent)}\n")
        processed += 1

    print(f"Done. {processed} photo(s) organised, {skipped} skipped.")
    print(f"Output folder: {output}")


if __name__ == "__main__":
    main()
