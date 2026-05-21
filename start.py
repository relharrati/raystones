import cv2
import numpy as np
import svgwrite
from collections import defaultdict
import os
from rhinestone_colors import RHINESTONE_COLORS
from rhinestone_sizes import RHINESTONE_SIZES

RHINESTONE_LIBRARY = [
    (i + 1, name, hex_val)
    for i, (name, hex_val) in enumerate(RHINESTONE_COLORS.items())
]

def hex_to_bgr(hex_color):
    hex_color = hex_color.lstrip("#")
    r, g, b = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
    return np.array([b, g, r])

def match_rhinestone_color(bgr_color):
    min_dist = float("inf")
    best_match = RHINESTONE_LIBRARY[0]
    for rid, name, hex_val in RHINESTONE_LIBRARY:
        lib_bgr = hex_to_bgr(hex_val)
        dist = np.linalg.norm(bgr_color - lib_bgr)
        if dist < min_dist:
            min_dist = dist
            best_match = (rid, name, hex_val)
    return best_match

def resize_image(image, print_size):
    width_map = {'small': 150, 'medium': 250, 'large': 350}
    target_width = width_map.get(print_size.lower(), 250)
    h, w = image.shape[:2]
    scale = target_width / w
    return cv2.resize(image, (int(w * scale), int(h * scale)))

def make_mask(image, threshold=200):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY_INV)
    return mask

def generate_rhinestones(image, mask, spacing=5):
    h, w = mask.shape
    stones = []
    for y in range(0, h, spacing):
        for x in range(0, w, spacing):
            if mask[y, x] > 0:
                bgr = image[y, x]
                rid, name, hex_val = match_rhinestone_color(bgr)
                stones.append((x, y, name, hex_val, rid))
    return stones

def save_svg(stones, output_path, stone_size_mm=3):
    if not stones:
        raise ValueError("No rhinestones generated!")

    width = max(x for x, _, _, _, _ in stones) + stone_size_mm * 2
    height = max(y for _, y, _, _, _ in stones) + stone_size_mm * 5
    dwg = svgwrite.Drawing(output_path, size=(width, height))
    summary = defaultdict(list)

    for x, y, name, hex_val, rid in stones:
        dwg.add(dwg.circle(center=(x, y), r=stone_size_mm / 2, fill=hex_val))
        summary[(rid, name, hex_val)].append((x, y))

    dwg.add(dwg.text(f'Total Stones: {len(stones)}', insert=(10, height - 40), fill='black', font_size=12))
    y_offset = height - 25
    for (rid, name, hex_val), coords in sorted(summary.items()):
        text = f'{name} (ID {rid}) — {len(coords)}'
        dwg.add(dwg.text(text, insert=(10, y_offset), fill=hex_val, font_size=12))
        y_offset += 15

    dwg.save()

def main():
    print("Raystones - CLI Mode")
    print("=" * 40)

    image_path = input("Image path (JPG/PNG): ").strip()
    if not os.path.exists(image_path):
        print("Error: Image not found.")
        return

    print("\nPrint sizes: small (150px), medium (250px), large (350px)")
    print_size = input("Print size (small / medium / large): ").strip().lower()

    try:
        spacing = int(input("Rhinestone spacing in px (default 5): ").strip() or "5")
    except ValueError:
        spacing = 5

    print("\nAvailable stone sizes:")
    for name, mm in RHINESTONE_SIZES.items():
        print(f"  {name}: {mm}mm")
    size_input = input("Stone size (e.g. SS10): ").strip()
    size = RHINESTONE_SIZES.get(size_input, 3.0)

    image = cv2.imread(image_path)
    if image is None:
        print("Error: Could not read image.")
        return

    image = resize_image(image, print_size)
    mask = make_mask(image)
    stones = generate_rhinestones(image, mask, spacing=spacing)
    output = os.path.splitext(image_path)[0] + "_rhinestone.svg"
    save_svg(stones, output, stone_size_mm=size)

    print(f"\nSaved: {output}")
    print(f"Total stones: {len(stones)}")
    colors_used = defaultdict(int)
    for _, _, name, _, _ in stones:
        colors_used[name] += 1
    print("Colors used:")
    for name, count in sorted(colors_used.items(), key=lambda x: -x[1]):
        print(f"  {name}: {count}")

if __name__ == "__main__":
    main()
