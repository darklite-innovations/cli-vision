from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path
import json
import base64
import cv2
from PIL import Image
import io

app = FastAPI(title="CLI Vision Bridge Dashboard")

# Inline Web UI
HTML_CONTENT = """
<!DOCTYPE html>
<html>
<head>
    <title>CLI Vision Bridge Dashboard</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #0f172a; color: #f8fafc; }
        .container { max-width: 900px; margin: 0 auto; }
        h1 { color: #38bdf8; text-align: center; }
        .card { background: #1e293b; border-radius: 8px; padding: 20px; margin-bottom: 20px; border: 1px solid #334155; }
        .btn { background: #0284c7; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; font-weight: bold; }
        .btn:hover { background: #0369a1; }
        input, select { padding: 8px; background: #0f172a; border: 1px solid #334155; color: white; border-radius: 4px; }
        pre { background: #0f172a; padding: 15px; border-radius: 4px; overflow-x: auto; color: #a5f3fc; }
        .preview-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; margin-top: 15px; }
        .preview-grid img { width: 100%; border-radius: 4px; border: 1px solid #334155; }
    </style>
</head>
<body>
    <div class="container">
        <h1>👁️ CLI Vision Bridge</h1>
        <p style="text-align: center; color: #94a3b8;">Universal MCP Server allowing CLI Agents (Codex, Opencode, Claude Code, Cursor) to "see" images and videos.</p>
        
        <div class="card">
            <h3>📌 Quick Setup for CLI Agents</h3>
            <p>Add this to your agent's MCP config file (e.g. <code>~/.config/opencode/config.json</code> or <code>~/.codex/config.toml</code>):</p>
            <pre>{
  "mcpServers": {
    "cli-vision": {
      "command": "python3",
      "args": ["/home/gg/cli-vision-mcp/vision_mcp.py"]
    }
  }
}</pre>
        </div>

        <div class="card">
            <h3>🧪 Test Media Inspector</h3>
            <form id="uploadForm">
                <input type="file" id="mediaFile" required>
                <button type="submit" class="btn">Process Media</button>
            </form>
            <div id="output"></div>
        </div>
    </div>

    <script>
        document.getElementById('uploadForm').onsubmit = async (e) => {
            e.preventDefault();
            const file = document.getElementById('mediaFile').files[0];
            const formData = new FormData();
            formData.append('file', file);

            const out = document.getElementById('output');
            out.innerHTML = '<p>Processing...</p>';

            const res = await fetch('/api/process', { method: 'POST', body: formData });
            const data = await res.json();
            
            let html = `<h4>Results for ${file.name}</h4><pre>${JSON.stringify(data.meta, null, 2)}</pre>`;
            if (data.frames) {
                html += '<h4>Extracted Frames / Preview</h4><div class="preview-grid">';
                data.frames.forEach(f => {
                    html += `<div><img src="${f.data_uri}"><p style="font-size:12px;text-align:center;">${f.timestamp || ''}s</p></div>`;
                });
                html += '</div>';
            }
            out.innerHTML = html;
        };
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_CONTENT

@app.post("/api/process")
async def process_media(file: UploadFile = File(...)):
    contents = await file.read()
    temp_path = Path(f"/tmp/{file.filename}")
    temp_path.write_bytes(contents)

    is_video = file.filename.endswith(('.mp4', '.mkv', '.avi', '.mov'))
    
    if is_video:
        cap = cv2.VideoCapture(str(temp_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frames = []
        count = 0
        step = int(fps * 5)
        frame_idx = 0
        while cap.isOpened() and count < 6:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret: break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb)
            pil.thumbnail((400, 400))
            buffered = io.BytesIO()
            pil.save(buffered, format="JPEG")
            b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
            frames.append({"timestamp": round(frame_idx/fps, 1), "data_uri": f"data:image/jpeg;base64,{b64}"})
            frame_idx += step
            count += 1
        cap.release()
        return JSONResponse({"meta": {"type": "video", "filename": file.filename}, "frames": frames})
    else:
        with Image.open(temp_path) as img:
            w, h = img.size
            img.thumbnail((600, 600))
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
            return JSONResponse({
                "meta": {"type": "image", "filename": file.filename, "dimensions": f"{w}x{h}"},
                "frames": [{"timestamp": 0, "data_uri": f"data:image/jpeg;base64,{b64}"}]
            })

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
