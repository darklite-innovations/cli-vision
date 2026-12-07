# 👁️ CLI Vision Bridge

**CLI Vision Bridge** is a universal Model Context Protocol (MCP) server that brings computer vision capabilities to text-based CLI coding agents (like **Opencode**, **Codex**, **Claude Code**, **Cursor**, etc.).

It acts as a visual interface for your AI, allowing it to "see" your local project images, videos, and even raw photography files (`.cr2`), and even **paint** images pixel-by-pixel in the terminal.

---

## 🚀 Key Features

| Tool | Capability |
|------|------------|
| **`inspect_image`** | Inspect images/RAW files, metadata, and generate Base64 URIs for multimodal analysis. |
| **`extract_video_frames`** | Slice `.mp4`, `.mkv`, `.avi`, `.mov`, `.webm` into interval-based keyframes. |
| **`image_ascii_preview`** | Get instant visual feedback as ASCII art directly in your terminal. |
| **`paint_ascii`** | Render an image as **colored ANSI escape blocks** so the CLI literally prints/paints the picture. |
| **`get_pixels`** | Return every pixel's `[r, g, b]` value so a CLI agent can reconstruct/paint it. |
| **`analyze_image_colors`** | Extract color palettes, dominant tones, hex/RGB distributions. |
| **`detect_edges`** | Canny edge detection for structural analysis and visual debugging. |
| **`detect_qr_codes`** | Detect and decode QR codes and barcodes. |
| **`analyze_image_stats`** | Metric-heavy reports: brightness, contrast, noise, entropy, sharpness. |
| **`compare_images`** | Pixel-level difference reporting with heatmap visualizations. |

---

## 📦 Getting Started

### 1. Requirements
- Python 3.8+
- `pip install mcp opencv-python-headless Pillow rawpy scikit-learn`

### 2. Configure Opencode
Add this to your `~/.config/opencode/opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "cli-vision": {
      "type": "local",
      "command": ["python3", "/home/gg/cli-vision-mcp/vision_mcp.py"],
      "enabled": true
    }
  }
}
```

Restart Opencode after saving.

### 3. Usage Examples
Ask Opencode directly:
- *"Inspect this image: /home/gg/image.png"*
- *"Paint this image in the terminal: /home/gg/photo.jpg"* → uses `paint_ascii`
- *"Get every pixel value: /home/gg/image.png"* → uses `get_pixels`
- *"Extract frames from /home/gg/video.webm"* → uses `extract_video_frames`
- *"Compare these two images: /path/to/a.jpg /path/to/b.jpg"*

---

## 🖥️ Interactive Dashboard
Run a local web UI to test media processing:

```bash
cd /home/gg/cli-vision-mcp
python3 dashboard.py
```
Open `http://localhost:8000` to upload files and run tools interactively.

---

## 📄 License
MIT License
