# Raystones

Convert any image into a rhinestone pattern SVG for crafting and printing.

## Features

- Web UI (localhost) and CLI mode
- 56 professional rhinestone colors
- Standard SS stone sizes (SS3-SS48)
- Adjustable spacing, width, and background threshold
- Max colors limiter for simpler designs
- Live preview with colored stone dots
- Download as SVG, PNG, or PDF
- Unique order code (RH-XXXXXX) for tracking

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run web UI
python server.py
```

Open **http://localhost:8001** in your browser.

Or open `web/index.html` directly for a **browser-only version** (no server needed).

## Usage

### Web UI (Server)

1. Upload an image (drag & drop or click)
2. Adjust settings (width, spacing, stone size, threshold, max colors)
3. Click **Preview** to see stone placement overlay
4. Click **Generate** to create the pattern
5. Download as SVG, PNG, or PDF

### CLI Mode

```bash
python start.py
```

You will be prompted for:
- Image path (JPG/PNG)
- Print size: `small` (150px), `medium` (250px), `large` (350px)
- Stone spacing in pixels (default: 5)
- Stone size (e.g. `SS10`)

The SVG is saved next to the original image.

### Browser Version (No Server)

Open `web/index.html` in any browser. Everything runs client-side — no Python, no server, no install.

## Settings

| Setting | Description | Recommended |
|---------|-------------|-------------|
| **Width** | Resized image width in pixels | 200-350 for most designs |
| **Spacing** | Distance between stone centers (px) | 4-6 dense, 8-12 sparse |
| **Threshold** | Brightness cutoff for background removal | 180-220; lower = removes more |
| **Stone Size** | Physical rhinestone size (SS standard) | SS10 (2.8mm) most common |
| **Max Colors** | Limit output to top N colors | 0 = all, 10-20 for practical use |

## Examples

### Simple Logo
- PNG with transparent or white background
- Width: 250px, Spacing: 5, Stone: SS10, Threshold: 200

### Photo Portrait
- High-contrast photo
- Width: 350px, Spacing: 4, Stone: SS6, Threshold: 180
- Expect 2000-5000 stones

### Text / Typography
- Black text on white background
- Width: 300px, Spacing: 6, Stone: SS16, Threshold: 200

## Stone Sizes

| Size | Diameter | Use Case |
|------|----------|----------|
| SS3  | 1.3mm | Very fine detail |
| SS6  | 2.0mm | Fine detail |
| SS10 | 2.8mm | Standard (most common) |
| SS16 | 4.0mm | Medium accents |
| SS20 | 4.8mm | Bold accents |
| SS30 | 6.5mm | Large stones |
| SS40 | 8.5mm | Statement pieces |

## Project Structure

```
raystones/
├── server.py              # FastAPI web server
├── start.py               # CLI mode
├── rhinestone_colors.py   # Color definitions
├── rhinestone_sizes.py    # Size definitions
├── templates/
│   └── index.html         # Server web UI
├── web/
│   ├── index.html         # Browser-only version (GitHub Pages)
│   └── README.md          # Deploy instructions
├── requirements.txt       # Python dependencies
└── README.md              # This file
```

## Troubleshooting

- **"Invalid image file"**: Make sure the file is a valid JPG or PNG
- **Too many stones**: Increase spacing or reduce width
- **Background not removed**: Lower the threshold (more aggressive)
- **Color mismatch**: Algorithm picks closest available rhinestone color
- **Too many colors**: Use the Max Colors slider to limit output
