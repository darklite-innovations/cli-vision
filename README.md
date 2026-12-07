# 👁️ CLI Vision Bridge

**CLI Vision Bridge** is a universal Model Context Protocol (MCP) server that brings computer vision capabilities to text-based CLI coding agents (including **Codex**, **Opencode**, **Claude Code**, **Cursor**, etc.).

It enables AI assistants to inspect images, analyze frame sequences in videos, generate terminal previews, and parse visual data directly from local files.

---

## 🚀 Features

| Tool | Description |
|------|-------------|
| **`inspect_image`** | Reads image files (PNG, JPG, WEBP, etc.), resizes them safely, extracts metadata, and generates a Base64 Data URI for multimodal LLMs. |
| **`extract_video_frames`** | Slices videos (`.mp4`, `.mkv`, `.avi`, `.mov`) into interval-based keyframes for step-by-step visual analysis over time. |
| **`image_ascii_preview`** | Renders a text-based ASCII representation directly inside standard CLI terminals for quick visual feedback. |
| **`analyze_image_colors`** | Extracts dominant colors, average color, and color distribution from an image (with optional K-means clustering). |
| **`detect_edges`** | Performs Canny edge detection, returns edge map visualization and edge density statistics. |
| **`detect_qr_codes`** | Detects and decodes QR codes and barcodes using OpenCV's built-in detectors. |
| **`analyze_image_stats`** | Computes brightness, contrast, sharpness (Laplacian variance), noise estimate, and entropy. |
| **`compare_images`** | Compares two images using MSE, PSNR, pixel difference ratio, and returns a heatmap visualization. |
| **Web Dashboard** | Localhost UI at `http://localhost:8000` to test media processing manually. |

---

## 📦 Installation & Setup

1. **Clone Repository**:
   ```bash
   git clone https://github.com/ggar/CLI-Vision-Bridge.git
   cd CLI-Vision-Bridge
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Register MCP Server with CLI Agents**:

   **Opencode / Claude Code / Codex Config** (`~/.config/opencode/config.json` or `mcp.json`):
   ```json
   {
     "mcpServers": {
       "cli-vision": {
         "command": "python3",
         "args": ["/path/to/CLI-Vision-Bridge/vision_mcp.py"]
       }
     }
   }
   ```

---

## 🛠️ Usage Examples

### Analyze Image Colors
```json
{
  "name": "analyze_image_colors",
  "arguments": {"image_path": "~/photo.jpg", "num_colors": 8}
}
```

### Detect Edges
```json
{
  "name": "detect_edges",
  "arguments": {"image_path": "~/photo.jpg", "low_threshold": 50, "high_threshold": 150}
}
```

### Detect QR Codes
```json
{
  "name": "detect_qr_codes",
  "arguments": {"image_path": "~/qrcode.png"}
}
```

### Analyze Image Statistics
```json
{
  "name": "analyze_image_stats",
  "arguments": {"image_path": "~/photo.jpg"}
}
```

### Compare Two Images
```json
{
  "name": "compare_images",
  "arguments": {"image_path1": "~/before.jpg", "image_path2": "~/after.jpg"}
}
```

---

## 📄 License
MIT License
