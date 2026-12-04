# 👁️ CLI Vision Bridge

**CLI Vision Bridge** is a universal Model Context Protocol (MCP) server that brings computer vision capabilities to text-based CLI coding agents (including **Codex**, **Opencode**, **Claude Code**, **Cursor**, etc.).

It enables AI assistants to inspect images, analyze frame sequences in videos, generate terminal previews, and parse visual data directly from local files.

---

## 🚀 Features

- **`inspect_image`**: Reads image files (PNG, JPG, WEBP, etc.), resizes them safely, extracts metadata, and generates a Base64 Data URI for multimodal LLMs.
- **`extract_video_frames`**: Slices videos (`.mp4`, `.mkv`, `.avi`, `.mov`) into interval-based keyframes for step-by-step visual analysis over time.
- **`image_ascii_preview`**: Renders a text-based ASCII representation directly inside standard CLI terminals for quick visual feedback.
- **Web Dashboard**: Localhost UI at `http://localhost:8000` to test media processing manually.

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

## 📄 License
MIT License
