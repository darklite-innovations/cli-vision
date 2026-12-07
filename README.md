# 👁️ CLI Vision Bridge

**CLI Vision Bridge** is a universal Model Context Protocol (MCP) server that brings computer vision capabilities to text-based CLI coding agents (like **Opencode**, **Codex**, **Claude Code**, **Cursor**, etc.).

It acts as a visual interface for your AI, allowing it to "see" your local project images, videos, and even raw photography files (`.cr2`).

---

## 🚀 Key Features

| Tool | Capability |
|------|------------|
| **`inspect_image`** | Inspect images/RAW files, metadata, and generate Base64 URIs for multimodal analysis. |
| **`extract_video_frames`** | Slice `.mp4`, `.mkv`, `.avi` into interval-based keyframes for visual debugging. |
| **`image_ascii_preview`** | Get instant visual feedback as ASCII art directly in your terminal. |
| **`analyze_image_colors`** | Extract color palettes, dominant tones, and hex/RGB distributions. |
| **`detect_edges`** | Canny edge detection for structural analysis and visual debugging. |
| **`detect_qr_codes`** | Detect and decode QR codes and barcodes. |
| **`analyze_image_stats`** | Metric-heavy reports: brightness, contrast, noise, entropy, and sharpness. |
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
  "mcp": {
    "cli-vision": {
      "type": "local",
      "command": ["python3", "/home/gg/cli-vision-mcp/vision_mcp.py"],
      "enabled": true
    }
  }
}
```

### 3. Usage
Simply ask your agent:
- *"Inspect this Canon RAW image: /path/to/photo.cr2"*
- *"Compare this before/after image pair"*
- *"Does this image contain any QR codes?"*
- *"Extract key frames from this video every 10 seconds"*

---

## 🛠️ Local Web Dashboard
Run the built-in dashboard to test media processing locally:

```bash
cd /home/gg/cli-vision-mcp
python3 web_dashboard.py
```
Open `http://localhost:8000` to interact with files directly.

---

## 📄 License
MIT License
