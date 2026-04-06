"""
photo_stat.py
Estimates how far each photo in trash_images was taken from the trash can.
Uses AFMeasuredDepth from iPhone EXIF metadata — no ML model needed.

Usage:
    /opt/anaconda3/bin/python photo_stat.py
"""

import os
import subprocess

# ── Config ───────────────────────────────────────────────────────────────────
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trash_images")
EXTENSIONS = {".heic", ".jpg", ".jpeg", ".png"}
OUTLIER_THRESHOLD = 500  # AF values above this are likely background misfires
# ─────────────────────────────────────────────────────────────────────────────


def get_af_depths(folder):
    """Use exiftool to batch extract AFMeasuredDepth for all images."""
    files = sorted([
        f for f in os.listdir(folder)
        if os.path.splitext(f)[1].lower() in EXTENSIONS
    ])
    if not files:
        return {}

    result = subprocess.run(
        ["exiftool", "-T", "-FileName", "-AFMeasuredDepth"] + files,
        cwd=folder,
        capture_output=True,
        text=True
    )

    depths = {}
    for line in result.stdout.strip().splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            filename, val = parts
            try:
                depths[filename] = int(val)
            except ValueError:
                depths[filename] = None

    return depths


def cm_to_ft(cm):
    return cm / 30.48


def main():
    if not os.path.isdir(FOLDER):
        print(f"ERROR: Could not find folder: {FOLDER}")
        return

    print(f"Reading AF depth metadata from trash_images/...\n")
    depths = get_af_depths(FOLDER)

    if not depths:
        print("No images found.")
        return

    valid = {f: v for f, v in depths.items() if v is not None and v < OUTLIER_THRESHOLD}
    outliers = {f: v for f, v in depths.items() if v is not None and v >= OUTLIER_THRESHOLD}
    missing = {f for f, v in depths.items() if v is None}

    for filename, cm in sorted(depths.items()):
        if cm is None:
            print(f"{filename:<40} no AF depth in metadata")
        elif cm >= OUTLIER_THRESHOLD:
            print(f"{filename:<40} {cm_to_ft(cm):>6.1f} ft  ({cm/100:.2f} m)  ⚠️  AF misfire (background lock)")
        else:
            print(f"{filename:<40} {cm_to_ft(cm):>6.1f} ft  ({cm/100:.2f} m)")

    print("\n" + "═" * 65)
    print(f"{'FILENAME':<40} {'DISTANCE':>20}")
    print("─" * 65)
    for filename, cm in sorted(valid.items(), key=lambda x: x[1]):
        print(f"{filename:<40} {cm_to_ft(cm):>6.1f} ft  ({cm/100:.2f} m)")
    print("═" * 65)

    if valid:
        closest_f, closest_cm = min(valid.items(), key=lambda x: x[1])
        farthest_f, farthest_cm = max(valid.items(), key=lambda x: x[1])
        avg_cm = sum(valid.values()) / len(valid)

        print(f"\n Closest shot:   {closest_f}  ({cm_to_ft(closest_cm):.1f} ft / {closest_cm/100:.2f} m)")
        print(f" Farthest shot:  {farthest_f}  ({cm_to_ft(farthest_cm):.1f} ft / {farthest_cm/100:.2f} m)")
        print(f" Average distance: {cm_to_ft(avg_cm):.1f} ft  ({avg_cm/100:.2f} m)")

    if outliers:
        print(f"\n  {len(outliers)} photo(s) flagged as AF misfires (camera focused on background):")
        for f, v in sorted(outliers.items()):
            print(f"   {f}  (raw value: {v})")

    if missing:
        print(f"\n {len(missing)} photo(s) had no AF depth tag: {', '.join(sorted(missing))}")

    print(f"\nNote: AFMeasuredDepth unit is centimeters (Apple iPhone maker note).")
    print(f"      Accuracy depends on what the camera autofocused on.")


if __name__ == "__main__":
    main()