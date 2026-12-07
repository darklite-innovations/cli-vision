import http.server
import socketserver
import json
import subprocess
from pathlib import Path

PORT = 8000

HTML_UI = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CLI Vision Bridge - Interactive Control Panel</title>
    <style>
        :root { --bg: #0f172a; --card: #1e293b; --accent: #38bdf8; --accent-hover: #0284c7; --text: #f8fafc; --muted: #94a3b8; --border: #334155; }
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); padding: 2rem; line-height: 1.5; }
        .container { max-width: 1000px; margin: 0 auto; }
        header { text-align: center; margin-bottom: 2rem; border-bottom: 1px solid var(--border); padding-bottom: 1.5rem; }
        h1 { color: var(--accent); font-size: 2.2rem; margin-bottom: 0.5rem; }
        p.subtitle { color: var(--muted); font-size: 1rem; }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-bottom: 2rem; }
        @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } }
        .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.5rem; }
        .card h3 { color: var(--accent); margin-bottom: 1rem; font-size: 1.1rem; }
        label { display: block; font-size: 0.85rem; color: var(--muted); margin-bottom: 0.4rem; margin-top: 0.8rem; }
        input[type="text"], select { width: 100%; padding: 0.75rem; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; color: var(--text); font-family: inherit; font-size: 0.9rem; }
        input[type="text"]:focus, select:focus { border-color: var(--accent); outline: none; }
        button { width: 100%; background: var(--accent); color: #000; border: none; padding: 0.75rem; border-radius: 6px; font-weight: bold; cursor: pointer; margin-top: 1.2rem; transition: background 0.2s; font-size: 0.95rem; }
        button:hover { background: var(--accent-hover); color: white; }
        pre { background: #000; border: 1px solid var(--border); border-radius: 8px; padding: 1rem; overflow-x: auto; color: #a5f3fc; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85rem; max-height: 500px; }
        .badge { display: inline-block; background: rgba(56, 189, 248, 0.1); color: var(--accent); border: 1px solid var(--accent); padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; margin-right: 0.4rem; font-weight: 600; }
        .tool-list { font-size: 0.85rem; color: var(--muted); margin-top: 1rem; }
        .tool-list li { margin-bottom: 0.4rem; }
        .img-preview { width: 100%; max-height: 300px; object-fit: contain; border-radius: 8px; border: 1px solid var(--border); margin-top: 1rem; display: none; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>👁️ CLI Vision Bridge</h1>
            <p class="subtitle">Universal MCP Server & Interactive Playground for CLI Coding Agents</p>
        </header>

        <div class="grid">
            <div class="card">
                <h3>🛠️ Test Vision Tools</h3>
                <label>File Path on Disk</label>
                <input type="text" id="filepath" value="/home/gg/aruco_bookmark.png" placeholder="/absolute/path/to/image.png">
                
                <label>Select MCP Tool Call</label>
                <select id="tool">
                    <option value="inspect_image">inspect_image (Metadata + Base64)</option>
                    <option value="image_ascii_preview">image_ascii_preview (Terminal ASCII)</option>
                    <option value="analyze_image_colors">analyze_image_colors (Palette & Dominant)</option>
                    <option value="detect_edges">detect_edges (Canny Edge Map)</option>
                    <option value="detect_qr_codes">detect_qr_codes (QR & Barcodes)</option>
                    <option value="analyze_image_stats">analyze_image_stats (Sharpness, Contrast)</option>
                    <option value="extract_video_frames">extract_video_frames (Keyframes)</option>
                </select>

                <button onclick="runTool()">▶ Run MCP Tool</button>

                <div class="tool-list">
                    <p style="color: var(--text); font-weight: 600; margin-bottom: 0.4rem;">Supports:</p>
                    <ul>
                        <li><span class="badge">Images</span> PNG, JPG, WEBP, BMP, TIFF, GIF</li>
                        <li><span class="badge">RAW</span> Canon .CR2 (via rawpy)</li>
                        <li><span class="badge">Videos</span> MP4, MKV, AVI, MOV</li>
                    </ul>
                </div>
            </div>

            <div class="card">
                <h3>📊 Tool Execution Result</h3>
                <img id="imgPreview" class="img-preview" alt="Preview">
                <pre id="output">Click "Run MCP Tool" to see JSON payload / ASCII output...</pre>
            </div>
        </div>

        <div class="card">
            <h3>🔌 Opencode / CLI Registration</h3>
            <p style="font-size: 0.9rem; color: var(--muted); margin-bottom: 0.8rem;">Add this to your <code>~/.config/opencode/opencode.json</code>:</p>
            <pre>{
  "mcp": {
    "cli-vision": {
      "type": "local",
      "command": ["python3", "/home/gg/cli-vision-mcp/vision_mcp.py"],
      "enabled": true
    }
  }
}</pre>
        </div>
    </div>

    <script>
        async function runTool() {
            const path = document.getElementById('filepath').value;
            const tool = document.getElementById('tool').value;
            const out = document.getElementById('output');
            const imgPrev = document.getElementById('imgPreview');
            
            out.innerText = "Running tool...";
            imgPrev.style.display = 'none';

            try {
                const res = await fetch('/api', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: path, tool: tool })
                });
                const data = await res.json();
                
                if (data.ascii) {
                    out.innerText = data.ascii;
                } else {
                    out.innerText = JSON.stringify(data, null, 2);
                }

                if (data.data_uri) {
                    imgPrev.src = data.data_uri;
                    imgPrev.style.display = 'block';
                }
            } catch (err) {
                out.innerText = "Error running tool: " + err.message;
            }
        }
    </script>
</body>
</html>"""

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_UI.encode())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/api':
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = json.loads(self.rfile.read(content_length))
            
            tool_name = post_data.get('tool', 'inspect_image')
            file_path = post_data.get('path', '')
            
            cmd = ["python3", "-c", f"import vision_mcp, json; print(vision_mcp.{tool_name}('{file_path}'))"]
            try:
                raw_out = subprocess.check_output(cmd, stderr=subprocess.STDOUT).decode()
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(raw_out.encode())
            except subprocess.CalledProcessError as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                err_resp = json.dumps({"error": e.output.decode()})
                self.wfile.write(err_resp.encode())

print(f"👁️ CLI Vision Bridge Interactive Dashboard running at http://localhost:{PORT}")
with socketserver.TCPServer(("", PORT), Handler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
