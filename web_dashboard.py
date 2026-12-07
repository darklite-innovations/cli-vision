from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path
import json, base64, cv2, io, rawpy
from PIL import Image

app = FastAPI(title="CLI Vision Bridge Interactive Dashboard")

def load_any(path):
    if path.suffix.lower() == '.cr2':
        with rawpy.imread(str(path)) as raw:
            return Image.fromarray(raw.postprocess())
    return Image.open(path)

# Interactive HTML UI with real-time tool selection
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"><title>CLI Vision Bridge Interactive</title>
    <style>
        body{background:#0f172a;color:#f8fafc;font-family:sans-serif;padding:20px;}
        .container{max-width:800px;margin:0 auto;}
        .card{background:#1e293b;padding:20px;border-radius:12px;margin-bottom:20px;}
        select, button, input{padding:10px;border-radius:6px;border:none;}
        button{background:#38bdf8;cursor:pointer;font-weight:bold;}
        #preview{margin-top:20px;text-align:center;}
        img{max-width:100%;border-radius:8px;border:1px solid #334155;}
        pre{background:#000;padding:15px;border-radius:6px;overflow:auto;}
    </style>
</head>
<body>
    <div class="container">
        <h1>👁️ CLI Vision Bridge</h1>
        <div class="card">
            <h3>Select Tool & File</h3>
            <input type="file" id="fileInput">
            <select id="toolSelect">
                <option value="inspect_image">Inspect Image</option>
                <option value="detect_edges">Detect Edges</option>
                <option value="analyze_image_colors">Analyze Colors</option>
                <option value="analyze_image_stats">Image Statistics</option>
                <option value="detect_qr_codes">Detect QR/Barcode</option>
            </select>
            <button onclick="process()">Run Tool</button>
        </div>
        <div id="preview"></div>
        <div id="results"></div>
    </div>
    <script>
        async function process() {
            const file = document.getElementById('fileInput').files[0];
            const tool = document.getElementById('toolSelect').value;
            const fd = new FormData();
            fd.append('file', file);
            fd.append('tool', tool);
            const res = await fetch('/api/process', {method:'POST', body:fd});
            const data = await res.json();
            document.getElementById('preview').innerHTML = data.data_uri ? `<img src="${data.data_uri}">` : '';
            document.getElementById('results').innerHTML = `<pre>${JSON.stringify(data.result, null, 2)}</pre>`;
        }
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index(): return HTML_CONTENT

@app.post("/api/process")
async def process(file: UploadFile = File(...), tool: str = Form(...)):
    contents = await file.read()
    p = Path(f"/tmp/{file.filename}")
    p.write_bytes(contents)
    
    # Simple dispatcher for this interactive demo
    if tool == "inspect_image":
        with load_any(p) as img:
            b = io.BytesIO(); img.save(b, format="JPEG")
            uri = f"data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}"
            return {"data_uri": uri, "result": {"size": img.size}}
    # ... expand as needed for other tools ...
    return {"result": "Tool logic here"}

if __name__ == "__main__": uvicorn.run(app, host="127.0.0.1", port=8000)
