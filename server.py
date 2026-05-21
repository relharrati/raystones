import cv2
import numpy as np
import os
import io
import string
import random
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import HTMLResponse, Response, FileResponse
from collections import defaultdict
from rhinestone_colors import RHINESTONE_COLORS
from rhinestone_sizes import RHINESTONE_SIZES

app = FastAPI(title="Raystones")

RHINESTONE_LIBRARY = [
    (i + 1, name, hex_val)
    for i, (name, hex_val) in enumerate(RHINESTONE_COLORS.items())
]

def generate_random_code(length=6):
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=length))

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

def resize_image(image, target_width):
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
                stones.append((int(x), int(y), name, hex_val, rid))
    return stones

def generate_preview(image, mask, stones, spacing=5):
    h, w = image.shape[:2]
    preview = np.full((h, w, 3), 255, dtype=np.uint8)
    stone_radius = max(1, spacing // 3)
    for x, y, name, hex_val, rid in stones:
        bgr = hex_to_bgr(hex_val)
        cv2.circle(preview, (x, y), stone_radius, bgr.tolist(), -1)
        cv2.circle(preview, (x, y), stone_radius, (50, 50, 50), 1)
    _, buf = cv2.imencode(".png", preview)
    return buf.tobytes()

def build_svg(stones, stone_size_mm=3):
    if not stones:
        raise ValueError("No rhinestones generated!")

    max_x = max(x for x, _, _, _, _ in stones)
    max_y = max(y for _, y, _, _, _ in stones)

    summary = defaultdict(int)
    for x, y, name, hex_val, rid in stones:
        summary[(rid, name, hex_val)] += 1

    sidebar_width = 160
    sidebar_x = max_x + stone_size_mm * 2 + 20
    width = sidebar_x + sidebar_width
    height = max_y + stone_size_mm * 5

    svg_parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        f'<rect width="100%" height="100%" fill="white"/>',
        f'<line x1="{sidebar_x - 10}" y1="0" x2="{sidebar_x - 10}" y2="{height}" stroke="#e0e0e0" stroke-width="1"/>'
    ]

    for x, y, name, hex_val, rid in stones:
        svg_parts.append(
            f'<circle cx="{x}" cy="{y}" r="{stone_size_mm / 2}" fill="{hex_val}"/>'
        )

    svg_parts.append(
        f'<text x="{sidebar_x}" y="18" font-size="11" fill="#333" font-family="Arial" font-weight="bold">Total: {len(stones)}</text>'
    )

    y_text = 36
    for (rid, name, hex_val), count in sorted(summary.items()):
        svg_parts.append(
            f'<circle cx="{sidebar_x + 5}" cy="{y_text - 3}" r="4" fill="{hex_val}" stroke="#ccc" stroke-width="0.5"/>'
        )
        svg_parts.append(
            f'<text x="{sidebar_x + 14}" y="{y_text}" font-size="10" fill="{hex_val}" font-family="Arial">{name} <tspan fill="#999">x{count}</tspan></text>'
        )
        y_text += 15

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)

def generate_png(stones, stone_size_mm=3, scale=4):
    if not stones:
        raise ValueError("No rhinestones generated!")

    width = int((max(x for x, _, _, _, _ in stones) + stone_size_mm * 2) * scale)
    height = int((max(y for _, y, _, _, _ in stones) + stone_size_mm * 5) * scale)

    canvas = np.full((height, width, 3), 255, dtype=np.uint8)
    r = int(stone_size_mm / 2 * scale)

    for x, y, name, hex_val, rid in stones:
        sx, sy = int(x * scale), int(y * scale)
        bgr = hex_to_bgr(hex_val)
        cv2.circle(canvas, (sx, sy), r, bgr.tolist(), -1)
        cv2.circle(canvas, (sx, sy), r, (80, 80, 80), 1)

    _, buf = cv2.imencode(".png", canvas)
    return buf.tobytes()

def generate_pdf(stones, stone_size_mm=3):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    from reportlab.graphics.shapes import Circle, Drawing
    from reportlab.graphics import renderPDF

    if not stones:
        raise ValueError("No rhinestones generated!")

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    page_w, page_h = letter

    margin = 20 * mm
    stone_r = stone_size_mm / 2 * mm
    max_x = max(x for x, _, _, _, _ in stones)
    max_y = max(y for _, y, _, _, _ in stones)

    sidebar_width = 50 * mm
    stones_area_w = page_w - 2 * margin - sidebar_width - 10 * mm
    stones_area_h = page_h - 2 * margin

    scale_x = stones_area_w / (max_x + stone_size_mm * 2) if max_x > 0 else 1
    scale_y = stones_area_h / (max_y + stone_size_mm * 5) if max_y > 0 else 1
    scale = min(scale_x, scale_y, 2 * mm)

    offset_x = margin
    offset_y = page_h - margin

    for x, y, name, hex_val, rid in stones:
        px = offset_x + x * scale
        py = offset_y - y * scale
        c.setFillColor(HexColor(hex_val))
        c.setStrokeColor(HexColor("#555555"))
        c.setLineWidth(0.3)
        c.circle(px, py, stone_r * scale / mm, fill=1, stroke=1)

    sidebar_x = offset_x + (max_x + stone_size_mm * 2) * scale + 10 * mm
    c.setStrokeColor(HexColor("#e0e0e0"))
    c.setLineWidth(0.5)
    c.line(sidebar_x - 5 * mm, page_h - margin, sidebar_x - 5 * mm, margin)

    c.setFont("Helvetica-Bold", 8)
    c.setFillColor(HexColor("#333333"))
    c.drawString(sidebar_x, page_h - margin - 5 * mm, f"Total: {len(stones)}")

    summary = defaultdict(int)
    for _, _, name, hex_val, rid in stones:
        summary[(rid, name, hex_val)] += 1

    y_info = page_h - margin - 14 * mm
    c.setFont("Helvetica", 7)
    dot_r = 2.5 * mm
    for (rid, name, hex_val), count in sorted(summary.items()):
        c.setFillColor(HexColor(hex_val))
        c.setStrokeColor(HexColor("#cccccc"))
        c.setLineWidth(0.3)
        c.circle(sidebar_x + dot_r, y_info - dot_r * 0.6, dot_r, fill=1, stroke=1)
        c.setFillColor(HexColor(hex_val))
        c.drawString(sidebar_x + 6 * mm, y_info - 2 * mm, f"{name} x{count}")
        y_info -= 10 * mm

    c.save()
    return buf.getvalue()

@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse("templates/index.html")

@app.post("/generate")
async def generate(
    file: UploadFile = File(...),
    width: int = Form(250),
    spacing: int = Form(5),
    stone_size: str = Form("SS10"),
    threshold: int = Form(200),
    max_colors: int = Form(0),
    preview: bool = Form(False),
    png: bool = Form(False),
    pdf: bool = Form(False)
):
    contents = await file.read()
    image = cv2.imdecode(np.frombuffer(contents, np.uint8), cv2.IMREAD_COLOR)

    if image is None:
        return {"error": "Invalid image file"}

    image = resize_image(image, width)
    mask = make_mask(image, threshold)
    stones = generate_rhinestones(image, mask, spacing)

    if not stones:
        return {"error": "No stones generated. Try lowering the background threshold."}

    if max_colors > 0:
        color_counts = defaultdict(int)
        for s in stones:
            color_counts[s[2]] += 1
        top_names = sorted(color_counts.keys(), key=lambda c: -color_counts[c])[:max_colors]
        top_set = set(top_names)
        name_to_entry = {name: (rid, name, hex_val) for rid, name, hex_val in RHINESTONE_LIBRARY}
        def remap(s):
            if s[2] in top_set:
                return s
            src_bgr = hex_to_bgr(name_to_entry[s[2]][2])
            best = min(top_names, key=lambda n: np.linalg.norm(src_bgr - hex_to_bgr(name_to_entry[n][2])))
            entry = name_to_entry[best]
            return (s[0], s[1], entry[1], entry[2], entry[0])
        stones = [remap(s) for s in stones]

    if preview or png:
        preview_bytes = generate_preview(image, mask, stones, spacing)
        return Response(content=preview_bytes, media_type="image/png")

    if pdf:
        size_mm = RHINESTONE_SIZES.get(stone_size, 3.0)
        try:
            pdf_bytes = generate_pdf(stones, size_mm)
            return Response(content=pdf_bytes, media_type="application/pdf")
        except ImportError:
            return {"error": "PDF support requires reportlab. Run: pip install reportlab"}

    size_mm = RHINESTONE_SIZES.get(stone_size, 3.0)
    svg_content = build_svg(stones, size_mm)
    random_code = generate_random_code()
    svg_content = svg_content.replace("</svg>", f"<!-- RH-{random_code} -->\n</svg>")

    summary = defaultdict(int)
    for _, _, name, _, _ in stones:
        summary[name] += 1

    return {
        "svg": svg_content,
        "random_code": random_code,
        "total_stones": len(stones),
        "colors": dict(sorted(summary.items(), key=lambda x: -x[1]))
    }

@app.get("/api/colors")
async def get_colors():
    return {"colors": {name: hex_val for name, hex_val in RHINESTONE_COLORS.items()}, "sizes": RHINESTONE_SIZES}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
