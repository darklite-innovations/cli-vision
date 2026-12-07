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

LANDING_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CLI Vision Bridge - See Your Files</title>
    <style>
        :root { --bg:#0f172a; --card:#1e293b; --accent:#38bdf8; --text:#f8fafc; --muted:#94a3b8; --border:#334155; }
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.6; }
        header { padding:3rem 1rem; text-align:center; background:linear-gradient(135deg,#0f172a 0%,#1e1b4b 100%); border-bottom:1px solid var(--border); }
        h1 { font-size:2.5rem; margin-bottom:.5rem; background:linear-gradient(to right,#38bdf8,#818cf8); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
        .subtitle { color:var(--muted); font-size:1.1rem; max-width:600px; margin:0 auto; }
        .container { max-width:1100px; margin:2rem auto; padding:0 1rem; }
        .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:1.5rem; margin-bottom:3rem; }
        .card { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:1.5rem; transition:transform .2s; }
        .card:hover { transform:translateY(-4px); border-color:var(--accent); }
        .card h3 { color:var(--accent); margin-bottom:.75rem; font-size:1.1rem; }
        .card p { color:var(--muted); font-size:.9rem; margin-bottom:1rem; }
        .badge { display:inline-block; background:#0f172a; color:var(--accent); border:1px solid var(--accent); border-radius:4px; padding:.2rem .6rem; font-size:.75rem; font-weight:bold; margin-bottom:.5rem; }
        .code { background:#0f172a; padding:1rem; border-radius:8px; border:1px solid var(--border); font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.85rem; overflow-x:auto; margin-bottom:1rem; }
        .setup { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:2rem; margin-bottom:3rem; }
        .setup h2 { color:var(--accent); margin-bottom:1rem; font-size:1.4rem; }
        .steps { display:grid; gap:1rem; }
        .step { display:flex; gap:.75rem; align-items:flex-start; }
        .num { background:var(--accent); color:#000; width:28px; height:28px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-weight:bold; flex-shrink:0; }
        .step p { color:var(--text); font-size:.95rem; }
        .step code { background:#0f172a; padding:.1rem .4rem; border-radius:4px; color:#a5f3fc; font-size:.85rem; }
        footer { padding:2rem 1rem; border-top:1px solid var(--border); text-align:center; color:var(--muted); font-size:.85rem; }
        .tool-table { width:100%; border-collapse:collapse; margin-top:1rem; }
        .tool-table th { text-align:left; color:var(--accent); padding:.75rem; border-bottom:1px solid var(--border); font-size:.85rem; }
        .tool-table td { padding:.75rem; border-bottom:1px solid var(--border); font-size:.9rem; color:var(--text); }
        .tool-table tr:hover td { background:#0f172a; }
    </style>
</head>
<body>
    <header>
        <h1>👁️ CLI Vision Bridge</h1>
        <p class="subtitle">Universal MCP server that brings computer vision to text-based CLI coding agents. Inspect images, extract video frames, analyze colors, detect edges, read QR codes, and more — all through MCP tool calls.</p>
    </header>

    <div class="container">
        <section class="setup">
            <h2>🔧 Setup for Opencode</h2>
            <div class="steps">
                <div class="step"><div class="num">1</div><p>Install dependencies: <code>pip install -r /home/gg/cli-vision-mcp/requirements.txt</code></p></div>
                <div class="step"><div class="num">2</div><p>Add to <code>~/.config/opencode/opencode.json</code> under the <code>mcp</code> section:</p></div>
                <div class="step"><div class="num">3</div><pre class="code">{&quot;mcp&quot;: { &quot;cli-vision&quot;: { &quot;type&quot;: &quot;local&quot;, &quot;command&quot;: [&quot;python3&quot;, &quot;/home/gg/cli-vision-mcp/vision_mcp.py&quot;], &quot;enabled&quot;: true } } }</pre></div>
                <div class="step"><div class="num">4</div><p>Restart Opencode. The vision tools are now available in every conversation.</p></div>
            </div>
        </section>

        <section>
            <h2 style="color:var(--accent);margin-bottom:1rem;font-size:1.4rem;">🛠️ Available Tools</h2>
            <table class="tool-table">
                <thead><tr><th>Tool</th><th>What it does</th><th>Returns</th></tr></thead>
                <tbody>
                    <tr><td><strong>inspect_image</strong></td><td>Reads image metadata and generates a Base64 data URI for multimodal LLMs</td><td>dimensions, mime type, data URI</td></tr>
                    <tr><td><strong>extract_video_frames</strong></td><td>Slices videos into interval-based keyframes</td><td>timestamped frame images</td></tr>
                    <tr><td><strong>image_ascii_preview</strong></td><td>Renders text-based ASCII art of an image</td><td>ASCII string</td></tr>
                    <tr><td><strong>analyze_image_colors</strong></td><td>Extracts dominant colors, average color, and palette distribution</td><td>hex/rgb colors, percentages</td></tr>
                    <tr><td><strong>detect_edges</strong></td><td>Performs Canny edge detection on an image</td><td>edge map data URI, edge density</td></tr>
                    <tr><td><strong>detect_qr_codes</strong></td><td>Detects and decodes QR codes and barcodes</td><td>decoded data, positions</td></tr>
                    <tr><td><strong>analyze_image_stats</strong></td><td>Computes brightness, contrast, sharpness, noise, entropy</td><td>numeric metrics</td></tr>
                    <tr><td><strong>compare_images</strong></td><td>Compares two images with MSE, PSNR, and difference heatmap</td><td>metrics, diff visualization</td></tr>
                </tbody>
            </table>
        </section>

        <section>
            <h2 style="color:var(--accent);margin-bottom:1rem;font-size:1.4rem;">🧪 Test It Live</h2>
            <form id="uploadForm" style="background:var(--card);border:1px solid var(--border);border-radius:12px;padding:2rem;max-width:500px;margin:0 auto;">
                <label style="display:block;margin-bottom:.5rem;color:var(--muted);font-size:.9rem;">Upload an image or video</label>
                <input type="file" id="mediaFile" required style="width:100%;padding:.75rem;background:#0f172a;border:1px solid var(--border);border-radius:6px;color:var(--text);margin-bottom:1rem;">
                <button type="submit" style="background:var(--accent);color:#000;border:none;padding:.75rem 1.5rem;border-radius:6px;font-weight:bold;width:100%;cursor:pointer;">Process Media</button>
            </form>
            <div id="output" style="margin-top:1.5rem;"></div>
        </section>
    </div>

    <footer>CLI Vision Bridge · Model Context Protocol · <a href="#" style="color:var(--accent);">MIT License</a></footer>

    <script>
        document.getElementById('uploadForm').onsubmit = async (e) => {
            e.preventDefault();
            const file = document.getElementById('mediaFile').files[0];
            const fd = new FormData(); fd.append('file', file);
            const out = document.getElementById('output');
            out.innerHTML = '<p style="color:var(--muted);">Processing...</p>';
            const res = await fetch('/api/process', {method:'POST', body:fd});
            const data = await res.json();
            let html = `<h3 style="color:var(--accent);margin-bottom:.5rem;">Results for ${file.name}</h3><pre style="background:#0f172a;padding:1rem;border-radius:6px;border:1px solid var(--border);font-size:.8rem;overflow:auto;">${JSON.stringify(data.meta, null, 2)}</pre>`;
            if (data.frames) {
                html += `<div style="margin-top:1rem;display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;">`;
                data.frames.forEach(f => {
                    html += `<div style="text-align:center;"><img src="${f.data_uri}" style="width:100%;border-radius:6px;border:1px solid var(--border);"><p style="font-size:.75rem;color:var(--muted);margin-top:.25rem;">${f.timestamp || 0}s</p></div>`;
                });
                html += '</div>';
            }
            out.innerHTML = html;
        };
    </script>
</body>
</html>"""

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
