# 🎬 Universal Media MCP

**Universal Media MCP** is a comprehensive Model Context Protocol (MCP) server that brings **full media analysis capabilities** to CLI coding agents (Opencode, Codex, Claude Code, Cursor, etc.).

It acts as a universal visual interface for your AI, allowing it to "see" and analyze **100+ formats** across images, videos, audio, and documents.

---

## 🚀 Key Features

| Tool | Capability |
|------|------------|
| **`inspect_image`** | Inspect any image/RAW/PDF: metadata + Base64 data URI for multimodal AI |
| **`paint_ascii`** | Render image as **colored ANSI escape blocks** — CLI literally prints the picture |
| **`get_pixels`** | Return every pixel's `[r, g, b]` so CLI can reconstruct/paint pixel-by-pixel |
| **`image_ascii_preview`** | Fast grayscale ASCII art preview |
| **`analyze_image_colors`** | Dominant colors, palette, hex/RGB distributions |
| **`detect_edges`** | Canny edge detection + edge map |
| **`detect_qr_codes`** | QR codes & barcodes |
| **`analyze_image_stats`** | Brightness, contrast, sharpness, noise, entropy |
| **`extract_video_frames`** | Keyframe extraction from any video format |
| **`compare_images`** | Pixel-level diff with MSE/PSNR |
| **`list_supported_formats`** | Query all 100+ supported extensions by category |
| **`check_format_support`** | Check if a specific file/extension is supported |

---

## 📦 Supported Formats (100+ Extensions)

### **Images** — 70+ formats
| Category | Extensions |
|----------|------------|
| **Raster** | png, jpg, jpeg, webp, bmp, tiff, tif, gif, ico, ppm, pgm, pbm, pnm, exr, hdr, pic, avif, jxl, tga, pcx, dds |
| **RAW Camera** | cr2, cr3, nef, arw, dng, orf, rw2, pef, raf, srw, x3f, iiq, 3fr, k25, kdc, dcr, mef, mos, mrw |
| **Vector** | svg, svgz, ai, eps, epsi, ps, pdf |
| **Layered** | psd, psb |
| **Modern** | heic, heif, avif, jxl |

### **Video** — 25+ formats
| Category | Extensions |
|----------|------------|
| **Standard** | mp4, m4v, mkv, mov, avi, webm, flv, wmv, ts, mts, m2ts, vob, ogv, 3gp, rm |
| **Raw/Pro** | braw, r3d, ari, mxf, cine |

### **Audio** — Metadata only
mp3, m4a, aac, flac, alac, wav, aiff, ape, ogg, opus, wma

### **Documents**
pdf (page extraction as images)

---

## 📦 Getting Started

### 1. Requirements
```bash
# Core (works out of the box)
pip install mcp opencv-python-headless Pillow rawpy scikit-learn

# Optional extensions
sudo apt install libheif-examples           # HEIC/HEIF
pip install cairosvg                        # AI/EPS
pip install pdf2image && sudo apt install poppler-utils  # PDF
sudo apt install ffmpeg                     # Raw video (BRAW, R3D, ARI)
```

### 2. Configure Any MCP-Compatible CLI

Add the following configuration to your CLI agent's MCP config file:

**Universal MCP Configuration:**
```json
{
  "mcp": {
    "universal-media": {
      "type": "local",
      "command": ["python3", "/path/to/universal-media-mcp/vision_mcp.py"],
      "enabled": true
    }
  }
}
```

**Agent-Specific Config File Locations:**
| CLI Agent | Config File Path |
|-----------|-----------------|
| **Opencode** | `~/.config/opencode/opencode.json` |
| **Claude Code** | `~/.claude/mcp.json` |
| **Codex** | `~/.codex/mcp.json` |
| **Cursor** | `~/.cursor/mcp.json` |
| **Custom/Other** | Refer to your agent's MCP documentation |

**Path Setup:**
- Clone the repository: `git clone https://github.com/darklite-innovations/cli-vision.git`
- Update the path in the command above to match your clone location
- Restart your CLI agent after adding the configuration

### 3. Usage Examples
Ask your AI CLI agent directly:
- *"Inspect this image: /home/gg/photo.heic"*
- *"Paint this RAW photo in terminal: /home/gg/IMG_1234.CR2"*
- *"Get every pixel value: /home/gg/image.png"*
- *"Extract frames from /home/gg/video.braw"*
- *"List all supported formats"*
- *"Check if .webm is supported"*

---


---

## 📄 License
MIT License
