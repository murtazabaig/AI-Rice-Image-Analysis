"""
Rice CV Pipeline — modular skeleton
-----------------------------------
This script mirrors the notebook's logic in reusable functions.
Adapt paths and threshold/morphology parameters as needed.
"""

from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
from skimage import io, color
from skimage.filters import threshold_otsu
from skimage.morphology import binary_opening, binary_closing, remove_small_objects
from skimage.measure import label, regionprops
from skimage.transform import rotate
from skimage.util import img_as_ubyte
import csv

def segment_grains(image: np.ndarray, min_size: int = 100):
    """Return binary mask for grains using Otsu thresholding + morphology."""
    if image.ndim == 3:
        gray = color.rgb2gray(image)
    else:
        gray = image
    th = threshold_otsu(gray)
    mask = gray > th
    mask = binary_opening(mask)
    mask = binary_closing(mask)
    mask = remove_small_objects(mask, min_size=min_size)
    return mask

def analyze_grains(image: np.ndarray, mask: np.ndarray):
    """Label components and yield props entries (orientation, length, width, bbox)."""
    lab = label(mask)
    for r in regionprops(lab):
        # Use bbox dims as a proxy; you can switch to major/minor_axis_length
        minr, minc, maxr, maxc = r.bbox
        length = max(maxr - minr, maxc - minc)
        width  = min(maxr - minr, maxc - minc)
        yield {
            "orientation_rad": r.orientation,
            "length": float(length),
            "width": float(width),
            "bbox": (minr, minc, maxr, maxc)
        }

def save_grain_crop(image: np.ndarray, bbox: Tuple[int,int,int,int], out_dir: Path, stem: str, idx: int):
    """Save a rotated/cropped grain ROI (simple crop here; rotation is optional)."""
    minr, minc, maxr, maxc = bbox
    crop = image[minr:maxr, minc:maxc]
    out_dir.mkdir(parents=True, exist_ok=True)
    io.imsave(out_dir / f"{stem}_grain_{idx:03d}.png", img_as_ubyte(crop))

def process_folder(root: Path, out_root: Path):
    """Process all images under a folder; write per-folder CSV and crops."""
    out_root.mkdir(parents=True, exist_ok=True)
    csv_path = out_root / f"{root.name}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Grain Number", "Orientation (rad)", "Length", "Width"])
        grain_idx = 1
        for p in sorted(root.glob("*")):
            if p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
                continue
            img = io.imread(p.as_posix())
            mask = segment_grains(img)
            count = 0
            for props in analyze_grains(img, mask):
                save_grain_crop(img, props["bbox"], out_root, p.stem, grain_idx)
                w.writerow([grain_idx, props["orientation_rad"], props["length"], props["width"]])
                grain_idx += 1
                count += 1
            print(f"{root.name} Pic {p.stem} total count is {count}")

def process_root(path: Path, out_dir: Path):
    """If path has subfolders, process each; otherwise process images directly in path."""
    subfolders = [d for d in path.iterdir() if d.is_dir()]
    if subfolders:
        for d in subfolders:
            process_folder(d, out_dir / d.name)
    else:
        process_folder(path, out_dir / path.name)

if __name__ == "__main__":
    # Example usage (edit these paths before running as a script)
    input_path = Path("data")       # replace with your dataset root
    output_dir = Path("output")     # where CSV and crops will be saved
    process_root(input_path, output_dir)
