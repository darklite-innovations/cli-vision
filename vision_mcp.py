from mcp.server.mcpserver import MCPServer
import base64
import json
import mimetypes
import os
import re
import shutil
import tempfile
import urllib.request
from pathlib import Path
import cv2
from PIL import Image
import numpy as np
import io
import rawpy
import subprocess
from typing import Optional, List


# ============================================================
# SUPPORTED FORMATS REFERENCE
# ============================================================
SUPPORTED_FORMATS = {
    "images": {
        "raster": ["png", "jpg", "jpeg", "jpe", "jfif", "webp", "bmp", "dib", "tiff", "tif", "gif", "ico", "ppm", "pgm", "pbm", "pnm", "exr", "hdr", "pic", "avif", "jxl", "tga", "vda", "icb", "pcx", "dds"],
        "raw": ["cr2", "cr3", "crw", "nef", "nrw", "arw", "srf", "sr2", "dng", "orf", "rw2", "raw", "pef", "raf", "srw", "x3f", "iiq", "3fr", "k25", "kdc", "dcr", "mef", "mos", "mrw"],
        "vector": ["svg", "svgz", "ai", "eps", "epsi", "ps", "pdf"],
        "layered": ["psd", "psb"],
        "modern": ["heic", "heif", "avif", "jxl"]
    },
    "video": {
        "standard": ["mp4", "m4v", "mkv", "mk3d", "mov", "qt", "avi", "webm", "flv", "f4v", "wmv", "asf", "ts", "mts", "m2ts", "vob", "ogv", "ogg", "3gp", "3g2", "rm", "rmvb"],
        "raw": ["braw", "r3d", "ari", "mxf", "cine", "raw"]
    },
    "audio": ["mp3", "m4a", "aac", "flac", "alac", "wav", "aiff", "ape", "ogg", "opus", "wma"],
    "documents": ["pdf"]
}

def _tmp_media_dir() -> Path:
    d = Path(os.environ.get("CLI_VISION_TMP", "/tmp/opencode/cli-vision"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save_bytes_to_temp(data: bytes, suffix: str = ".png") -> Path:
    fd, name = tempfile.mkstemp(prefix="pasted_", suffix=suffix, dir=str(_tmp_media_dir()))
    os.close(fd)
    p = Path(name)
    p.write_bytes(data)
    return p


def _read_clipboard_image() -> Path:
    """Try to read an image from the system clipboard (Wayland/X11/macOS)."""
    # Wayland
    if shutil.which("wl-paste"):
        r = subprocess.run(["wl-paste", "--type", "image/png"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return _save_bytes_to_temp(r.stdout, ".png")
        # sometimes only text/uri list is available
        r = subprocess.run(["wl-paste", "--no-newline"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            text = r.stdout.decode("utf-8", errors="ignore").strip()
            p = _maybe_path_from_text(text)
            if p:
                return p

    # X11
    if shutil.which("xclip"):
        # Prefer image data from clipboard
        r = subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png", "-o"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return _save_bytes_to_temp(r.stdout, ".png")
        # Fallback: maybe clipboard contains a file path/URI (copied file)
        r = subprocess.run(["xclip", "-selection", "clipboard", "-o"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            text = r.stdout.decode("utf-8", errors="ignore").strip()
            p = _maybe_path_from_text(text)
            if p:
                return p
    if shutil.which("xsel"):
        r = subprocess.run(["xsel", "--clipboard", "--output"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            text = r.stdout.decode("utf-8", errors="ignore").strip()
            p = _maybe_path_from_text(text)
            if p:
                return p

    # macOS
    if shutil.which("pngpaste"):
        out = _tmp_media_dir() / "clipboard.png"
        r = subprocess.run(["pngpaste", str(out)], capture_output=True)
        if r.returncode == 0 and out.exists() and out.stat().st_size > 0:
            return out
    if shutil.which("osascript"):
        out = _tmp_media_dir() / "clipboard.png"
        script = (
            'set outFile to (POSIX file "' + str(out) + '")\n'
            'try\n'
            'set pngData to the clipboard as «class PNGf»\n'
            'set f to open for access outFile with write permission\n'
            'set eof f to 0\n'
            'write pngData to f\n'
            'close access f\n'
            'return "ok"\n'
            'on error\n'
            'try\nclose access outFile\nend try\n'
            'return "no"\n'
            'end try'
        )
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        if r.returncode == 0 and "ok" in (r.stdout or "") and out.exists() and out.stat().st_size > 0:
            return out

    raise Exception(
        "No image found in clipboard. Save the pasted image to a file and pass its path, "
        "or install a clipboard tool (wl-paste/xclip/pngpaste) so clipboard images can be read."
    )


def _maybe_path_from_text(text: str):
    text = text.strip().strip('"').strip("'")
    if text.lower().startswith("file://"):
        text = urllib.request.url2pathname(text[7:])
    if "\n" in text:
        # may be a file list; pick first image-like path
        for line in text.splitlines():
            line = line.strip()
            if line.lower().startswith("file://"):
                line = urllib.request.url2pathname(line[7:])
            if line and Path(line).expanduser().exists():
                return Path(line).expanduser().resolve()
        return None
    p = Path(text).expanduser()
    if p.exists():
        return p.resolve()
    return None


def resolve_media_path(image_path: str, allow_clipboard: bool = True) -> Path:
    """Resolve a user-supplied image reference to a local file path.

    Accepts:
    - local file paths (including ~ and file://)
    - 'clipboard' / 'clip' / 'paste' to read from system clipboard
    - data:...;base64,... image URIs
    - raw base64 image payloads
    - http(s) URLs
    """
    if image_path is None:
        raise Exception("image_path is required")
    raw = str(image_path).strip()
    if not raw:
        if allow_clipboard:
            return _read_clipboard_image()
        raise Exception("Empty path")

    # Strip surrounding quotes that some CLIs add
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        raw = raw[1:-1].strip()

    lower = raw.lower()
    if allow_clipboard and lower in {"clipboard", "clip", "paste", "pasted", "from_clipboard", "__clipboard__"}:
        return _read_clipboard_image()

    # data URI
    if lower.startswith("data:"):
        m = re.match(r"^data:([^;,]+)?(;base64)?,(.*)$", raw, re.DOTALL)
        if not m:
            raise Exception("Invalid data URI")
        mime = (m.group(1) or "image/png").lower()
        is_b64 = bool(m.group(2))
        payload = m.group(3)
        if is_b64:
            data = base64.b64decode(payload, validate=False)
        else:
            data = urllib.request.unquote_to_bytes(payload)
        ext = mimetypes.guess_extension(mime) or ".png"
        if ext == ".jpe":
            ext = ".jpg"
        return _save_bytes_to_temp(data, ext)

    # HTTP(S) URL
    if lower.startswith("http://") or lower.startswith("https://"):
        req = urllib.request.Request(raw, headers={"User-Agent": "cli-vision-mcp/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        ext = mimetypes.guess_extension(ctype) or Path(urllib.request.urlparse(raw).path).suffix or ".img"
        if ext == ".jpe":
            ext = ".jpg"
        return _save_bytes_to_temp(data, ext)

    # file:// or normal path
    candidate = raw
    if lower.startswith("file://"):
        candidate = urllib.request.url2pathname(raw[7:])
    p = Path(candidate).expanduser()
    if p.exists():
        return p.resolve()

    # Raw base64 (no data: prefix) - heuristic: long-ish, base64-ish
    compact = re.sub(r"\s+", "", raw)
    if len(compact) > 64 and re.fullmatch(r"[A-Za-z0-9+/=_-]+", compact):
        try:
            # support urlsafe base64 too
            pad = "=" * ((4 - len(compact) % 4) % 4)
            data = base64.b64decode(compact + pad, validate=False)
            if data[:8] == b"\x89PNG\r\n\x1a\n":
                ext = ".png"
            elif data[:3] == b"\xff\xd8\xff":
                ext = ".jpg"
            elif data[:6] in (b"GIF87a", b"GIF89a"):
                ext = ".gif"
            elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                ext = ".webp"
            else:
                ext = ".img"
            return _save_bytes_to_temp(data, ext)
        except Exception:
            pass

    # Last attempt: maybe the user pasted a path with extra text; extract existing path
    m = re.search(r"(/[^'\"]+\.(?:png|jpe?g|webp|gif|bmp|tiff?|heic|heif|avif|svg|pdf|cr2|cr3|nef|arw|dng|psd|mp4|mov|mkv|webm))", raw, re.IGNORECASE)
    if m:
        p2 = Path(m.group(1)).expanduser()
        if p2.exists():
            return p2.resolve()

    raise Exception(f"File not found: {raw}")


def get_supported_formats() -> dict:
    """Return all supported file extensions organized by category."""
    return SUPPORTED_FORMATS

def is_supported(file_path: str) -> bool:
    """Check if a file extension is supported."""
    ext = Path(file_path).suffix.lower().lstrip('.')
    for category in SUPPORTED_FORMATS.values():
        if isinstance(category, dict):
            for subcat in category.values():
                if ext in subcat:
                    return True
        elif isinstance(category, list):
            if ext in category:
                return True
    return False

app = MCPServer(
    name="universal-media-mcp",
    version="1.1.0",
    description="Universal media analysis for CLI agents: images (PNG, JPG, WebP, HEIC, RAW, PSD, AI, SVG, PDF), videos (MP4, MKV, WebM, MOV, RAW), audio metadata, and documents. Supports 100+ formats with true-color terminal rendering, pixel extraction, and frame analysis. Accepts local paths, URLs, data URIs, base64, and clipboard/pasted images."
)

def load_any(path):
    if path.suffix.lower() == '.cr2':
        with rawpy.imread(str(path)) as raw:
            return Image.fromarray(raw.postprocess())
    if path.suffix.lower() in ('.heic', '.heif'):
        try:
            return Image.open(path)
        except Exception:
            result = subprocess.run(
                ["heif-convert", str(path), "/tmp/__heic_conv.png"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return Image.open("/tmp/__heic_conv.png")
            raise Exception(f"HEIC not supported. Install libheif: {result.stderr}")
    if path.suffix.lower() == '.psd':
        return Image.open(path)
    if path.suffix.lower() in ('.ai', '.eps'):
        try:
            import cairosvg
            return cairosvg.svg2png(url=str(path), output_width=1024)
        except ImportError:
            raise Exception("AI/EPS support requires 'pip install cairosvg'")
    if path.suffix.lower() == '.pdf':
        try:
            from pdf2image import convert_from_path
            pages = convert_from_path(str(path), first_page=1, last_page=1)
            return pages[0]
        except ImportError:
            raise Exception("PDF support requires 'pip install pdf2image poppler-utils'")
    return Image.open(path)

@app.tool(
    name="inspect_image",
    description="Inspect an image/RAW file: returns dimensions, format, file size, and a base64 data URI. Accepts a local path, file:// path, http(s) URL, data: URI, raw base64, or 'clipboard' to read a pasted image from the system clipboard."
)
def inspect_image(image_path: str, max_dimension: int = 1024) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    file_size = path.stat().st_size
    mime_type, _ = mimetypes.guess_type(str(path))
    mime_type = mime_type or "image/jpeg"

    try:
        with load_any(path) as img:
            width, height = img.size
            if max(width, height) > max_dimension:
                img.thumbnail((max_dimension, max_dimension))
            
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
            
            return json.dumps({
                "status": "success",
                "file_path": str(path),
                "original_dimensions": {"width": width, "height": height},
                "mime_type": mime_type,
                "data_uri": f"data:{mime_type};base64,{img_base64}"
            }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="extract_video_frames",
    description="Extract key frames from a video file. Accepts local path/URL/data URI/base64 or 'clipboard' (for clipboard image). "
)
def extract_video_frames(video_path: str, interval_seconds: int = 5, max_frames: int = 5) -> str:
    try:
        path = resolve_media_path(video_path)
    except Exception as e:
        return json.dumps({"error": str(e)})

    # Handle raw video formats via ffprobe/ffmpeg
    raw_exts = ('.braw', '.r3d', '.ari', '.mxf')
    if path.suffix.lower() in raw_exts:
        try:
            import subprocess
            # Extract first frame using ffmpeg
            out_path = f"/tmp/__raw_frame_{path.stem}.png"
            result = subprocess.run([
                'ffmpeg', '-y', '-i', str(path),
                '-vframes', '1', '-q:v', '2', out_path
            ], capture_output=True, text=True, timeout=30)
            if result.returncode == 0 and Path(out_path).exists():
                return extract_video_frames(out_path, interval_seconds, max_frames)
            raise Exception(f"Raw video format requires ffmpeg: {result.stderr}")
        except Exception as e:
            return json.dumps({"error": f"Raw video: {e}"})

    cap = cv2.VideoCapture(str(path))
    extracted = []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = int(fps * interval_seconds)

    count = 0
    frame_idx = 0
    while cap.isOpened() and count < max_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret: break
        
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)
        pil.thumbnail((512, 512))
        
        buffered = io.BytesIO()
        pil.save(buffered, format="JPEG", quality=85)
        b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        extracted.append({"timestamp": round(frame_idx/fps, 2), "data_uri": f"data:image/jpeg;base64,{b64}"})
        frame_idx += step
        count += 1
    
    cap.release()
    return json.dumps({"frames": extracted}, indent=2)

@app.tool(
    name="image_ascii_preview",
    description="Renders a text-based ASCII representation of an image. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def image_ascii_preview(image_path: str, width: int = 60) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        with load_any(path) as img:
            img = img.convert("L")
            aspect_ratio = img.height / img.width
            new_height = int(width * aspect_ratio * 0.55)
            img = img.resize((width, new_height))
            
            chars = "@%#*+=-:. "
            pixels = np.array(img)
            ascii_str = ""
            for row in pixels:
                for pixel in row:
                    ascii_str += chars[min(pixel // 25, len(chars)-1)]
                ascii_str += "\n"
            return json.dumps({"ascii": ascii_str})
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="paint_ascii",
    description="Renders an image as colored ANSI escape blocks so the CLI can literally print/paint the picture in the terminal. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def paint_ascii(image_path: str, width: int = 80) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        with load_any(path) as img:
            img = img.convert("RGB")
            aspect_ratio = img.height / img.width
            new_height = int(width * aspect_ratio * 0.5)
            img = img.resize((width, new_height))
            
            pixels = np.array(img)
            lines = []
            for y in range(new_height):
                line = ""
                for x in range(width):
                    r, g, b = pixels[y, x]
                    line += f"\033[48;2;{r};{g};{b}m  \033[0m"
                lines.append(line)
            
            return json.dumps({"ascii_art": "\n".join(lines)})
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="get_pixels",
    description="Returns the full RGB pixel grid of an image so a CLI agent can paint/reconstruct it pixel by pixel. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def get_pixels(image_path: str, max_dimension: int = 100) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        with load_any(path) as img:
            img = img.convert("RGB")
            img.thumbnail((max_dimension, max_dimension))
            width, height = img.size
            pixels = list(img.getdata())
            
            rgb_grid = []
            for y in range(height):
                row = []
                for x in range(width):
                    r, g, b = pixels[y * width + x]
                    row.append({"x": x, "y": y, "rgb": [r, g, b]})
                rgb_grid.append(row)
            
            gray = img.convert("L")
            gray_pixels = list(gray.getdata())
            chars = "@%#*+=-:. "
            ascii_str = ""
            for y in range(height):
                for x in range(width):
                    p = gray_pixels[y * width + x]
                    ascii_str += chars[min(p // 25, len(chars)-1)]
                ascii_str += "\n"
            
            return json.dumps({
                "status": "success",
                "dimensions": {"width": width, "height": height},
                "total_pixels": width * height,
                "pixels": rgb_grid,
                "ascii_preview": ascii_str
            }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="analyze_image_colors",
    description="Analyze image color palette: returns dominant colors, average color, and color distribution. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def analyze_image_colors(image_path: str, num_colors: int = 8) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        try:
            from sklearn.cluster import KMeans
            with load_any(path) as img:
                img = img.convert("RGB")
                img.thumbnail((200, 200))
                pixels = np.array(img).reshape(-1, 3)
                
                kmeans = KMeans(n_clusters=min(num_colors, len(pixels)), random_state=42, n_init=10)
                kmeans.fit(pixels)
                
                colors = kmeans.cluster_centers_.astype(int)
                labels = kmeans.labels_
                from collections import Counter
                counts = Counter(labels)
                total = len(labels)
                
                dominant_colors = []
                for idx, count in counts.most_common():
                    color = colors[idx]
                    hex_color = '#{:02x}{:02x}{:02x}'.format(*color)
                    dominant_colors.append({
                        "rgb": color.tolist(),
                        "hex": hex_color,
                        "percentage": round(count / total * 100, 2)
                    })
                
                avg_color = pixels.mean(axis=0).astype(int)
                avg_hex = '#{:02x}{:02x}{:02x}'.format(*avg_color)
                
                return json.dumps({
                    "dominant_colors": dominant_colors,
                    "average_color": {"rgb": avg_color.tolist(), "hex": avg_hex},
                    "unique_colors_estimate": len(np.unique(pixels.view(np.void), axis=0))
                }, indent=2)
        except ImportError:
            with load_any(path) as img:
                img = img.convert("RGB")
                img.thumbnail((200, 200))
                pixels = np.array(img).reshape(-1, 3)
                quantized = (pixels // 32) * 32
                unique, counts = np.unique(quantized.view(np.void), axis=0, return_counts=True)
                sorted_idx = np.argsort(counts)[::-1]
                dominant_colors = []
                total = len(pixels)
                for idx in sorted_idx[:num_colors]:
                    color = unique[idx].view(np.uint8).reshape(3)
                    hex_color = '#{:02x}{:02x}{:02x}'.format(*color)
                    dominant_colors.append({
                        "rgb": color.tolist(),
                        "hex": hex_color,
                        "percentage": round(counts[idx] / total * 100, 2)
                    })
                avg_color = pixels.mean(axis=0).astype(int)
                avg_hex = '#{:02x}{:02x}{:02x}'.format(*avg_color)
                return json.dumps({
                    "dominant_colors": dominant_colors,
                    "average_color": {"rgb": avg_color.tolist(), "hex": avg_hex},
                    "unique_colors_estimate": len(unique)
                }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="detect_edges",
    description="Detect edges in an image using Canny edge detection. Returns edge map as base64 and edge statistics. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def detect_edges(image_path: str, low_threshold: int = 50, high_threshold: int = 150) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        img = cv2.imread(str(path))
        if img is None:
            return json.dumps({"error": "Failed to read image"})
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, low_threshold, high_threshold)
        
        edge_pixels = np.count_nonzero(edges)
        total_pixels = edges.shape[0] * edges.shape[1]
        edge_density = edge_pixels / total_pixels
        
        edge_img = Image.fromarray(edges)
        edge_img.thumbnail((512, 512))
        buffered = io.BytesIO()
        edge_img.save(buffered, format="PNG")
        edge_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        return json.dumps({
            "edge_density": round(edge_density, 4),
            "edge_pixel_count": int(edge_pixels),
            "total_pixels": int(total_pixels),
            "data_uri": f"data:image/png;base64,{edge_base64}"
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="detect_qr_codes",
    description="Detect and decode QR codes and barcodes in an image using OpenCV. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def detect_qr_codes(image_path: str) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        img = cv2.imread(str(path))
        if img is None:
            return json.dumps({"error": "Failed to read image"})
        
        qr_detector = cv2.QRCodeDetector()
        retval, decoded_info, points, straight_qrcode = qr_detector.detectAndDecodeMulti(img)
        
        results = []
        if retval and decoded_info:
            for i, info in enumerate(decoded_info):
                if info:
                    results.append({
                        "type": "qr_code",
                        "data": info,
                        "points": points[i].tolist() if points is not None and len(points) > i else []
                    })
        
        try:
            bd = cv2.barcode_BarcodeDetector()
            retval_b, decoded_info_b, decoded_type_b, points_b = bd.detectAndDecodeMulti(img)
            if retval_b and decoded_info_b:
                for i, info in enumerate(decoded_info_b):
                    if info:
                        results.append({
                            "type": decoded_type_b[i] if i < len(decoded_type_b) else "barcode",
                            "data": info,
                            "points": points_b[i].tolist() if points_b is not None and len(points_b) > i else []
                        })
        except AttributeError:
            pass
        
        return json.dumps({"detected": results, "count": len(results)}, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="analyze_image_stats",
    description="Analyze basic image statistics: brightness, contrast, sharpness, noise estimate. Accepts local path/URL/data URI/base64 or 'clipboard' for pasted images."
)
def analyze_image_stats(image_path: str) -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        img = cv2.imread(str(path))
        if img is None:
            return json.dumps({"error": "Failed to read image"})
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        brightness = float(np.mean(gray))
        contrast = float(np.std(gray))
        
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        sharpness = float(laplacian.var())
        
        median = cv2.medianBlur(gray, 3)
        noise = float(np.mean(np.abs(gray.astype(float) - median.astype(float))))
        
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = hist.flatten()
        entropy = float(-np.sum((hist/np.sum(hist)) * np.log2(hist/np.sum(hist) + 1e-10)))
        
        return json.dumps({
            "brightness": round(brightness, 2),
            "contrast": round(contrast, 2),
            "sharpness": round(sharpness, 2),
            "noise_estimate": round(noise, 2),
            "entropy": round(entropy, 2),
            "dimensions": {"width": gray.shape[1], "height": gray.shape[0]}
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@app.tool(
    name="compare_images",
    description="Compare two images and return difference metrics and visualization. Accepts local paths/URLs/data URIs/base64 or 'clipboard' for pasted images."
)
def compare_images(image_path1: str, image_path2: str) -> str:
    try:
        path1 = resolve_media_path(image_path1)
        path2 = resolve_media_path(image_path2)
    except Exception as e:
        return json.dumps({"error": str(e)})
    
    try:
        img1 = cv2.imread(str(path1))
        img2 = cv2.imread(str(path2))
        
        if img1 is None or img2 is None:
            return json.dumps({"error": "Failed to read one or both images"})
        
        if img1.shape != img2.shape:
            h, w = min(img1.shape[0], img2.shape[0]), min(img1.shape[1], img2.shape[1])
            img1 = cv2.resize(img1, (w, h))
            img2 = cv2.resize(img2, (w, h))
        
        diff = cv2.absdiff(img1, img2)
        gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        
        mse = float(np.mean((img1.astype(float) - img2.astype(float)) ** 2))
        if mse > 0:
            psnr = 20 * np.log10(255.0 / np.sqrt(mse))
        else:
            psnr = float('inf')
        
        diff_pixels = np.count_nonzero(gray_diff > 10)
        total_pixels = gray_diff.shape[0] * gray_diff.shape[1]
        diff_ratio = diff_pixels / total_pixels
        
        diff_colored = cv2.applyColorMap(gray_diff, cv2.COLORMAP_JET)
        diff_img = Image.fromarray(cv2.cvtColor(diff_colored, cv2.COLOR_BGR2RGB))
        diff_img.thumbnail((512, 512))
        buffered = io.BytesIO()
        diff_img.save(buffered, format="PNG")
        diff_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        return json.dumps({
            "mse": round(mse, 2),
            "psnr": round(psnr, 2) if psnr != float('inf') else "identical",
            "difference_ratio": round(diff_ratio, 4),
            "different_pixels": int(diff_pixels),
            "total_pixels": int(total_pixels),
            "data_uri": f"data:image/png;base64,{diff_base64}"
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})



def _ocr_with_tesseract(img, lang="eng"):
    import pytesseract
    # If tesseract binary is missing, pytesseract raises; let caller handle.
    text = pytesseract.image_to_string(img, lang=lang)
    data = None
    try:
        data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
    except Exception:
        data = None
    return text, data, "tesseract"


def _ocr_with_rapidocr(img):
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    result, _ = engine(np.array(img.convert("RGB")))
    lines = []
    if result:
        for item in result:
            # item: [box, text, score]
            if len(item) >= 3:
                lines.append({"text": str(item[1]), "confidence": float(item[2])})
            elif len(item) >= 2:
                lines.append({"text": str(item[1]), "confidence": None})
    text = "\n".join([l["text"] for l in lines])
    return text, lines, "rapidocr"


@app.tool(
    name="read_text",
    description="Read/OCR text from an image or a pasted/clipboard image. Accepts local path/URL/data URI/base64 or 'clipboard'. Returns extracted text. Use this when the user asks what text an image/screenshot says."
)
def read_text(image_path: str, lang: str = "eng") -> str:
    try:
        path = resolve_media_path(image_path)
    except Exception as e:
        return json.dumps({"error": str(e)})

    try:
        with load_any(path) as img:
            img = img.convert("RGB")
            errors = []

            # 1) tesseract (best when installed)
            try:
                text, data, engine = _ocr_with_tesseract(img, lang=lang)
                words = []
                if isinstance(data, dict) and data.get("text"):
                    for i, t in enumerate(data["text"]):
                        t = (t or "").strip()
                        if not t:
                            continue
                        try:
                            conf = float(data.get("conf", [None]*len(data["text"]))[i])
                        except Exception:
                            conf = None
                        words.append({"text": t, "confidence": conf})
                return json.dumps({
                    "status": "success",
                    "engine": engine,
                    "file_path": str(path),
                    "text": (text or "").strip(),
                    "words": words[:500],
                }, indent=2)
            except Exception as e:
                errors.append(f"tesseract: {e}")

            # 2) rapidocr (pure python)
            try:
                text, lines, engine = _ocr_with_rapidocr(img)
                return json.dumps({
                    "status": "success",
                    "engine": engine,
                    "file_path": str(path),
                    "text": (text or "").strip(),
                    "lines": lines[:500],
                }, indent=2)
            except Exception as e:
                errors.append(f"rapidocr: {e}")

            return json.dumps({
                "status": "error",
                "file_path": str(path),
                "error": "No OCR engine available.",
                "details": errors,
                "hint": "Install one of: (1) sudo apt install tesseract-ocr (and keep pytesseract) OR (2) pip install --user rapidocr-onnxruntime. Then retry."
            }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


@app.tool(
    name="ocr_image",
    description="Alias of read_text. OCR/read text from an image (path/URL/data URI/base64/clipboard)."
)
def ocr_image(image_path: str, lang: str = "eng") -> str:
    return read_text(image_path=image_path, lang=lang)


@app.tool(
    name="list_supported_formats",
    description="List all supported file extensions organized by category (images, video, audio, documents)."
)
def list_supported_formats() -> str:
    import json
    return json.dumps(get_supported_formats(), indent=2)

@app.tool(
    name="check_format_support",
    description="Check if a specific file extension or path is supported by the MCP server."
)
def check_format_support(file_path: str) -> str:
    import json
    ext = Path(file_path).suffix.lower().lstrip('.')
    supported = is_supported(file_path)
    category = None
    subcategory = None
    for cat, subcats in SUPPORTED_FORMATS.items():
        if isinstance(subcats, dict):
            for subcat_name, exts in subcats.items():
                if ext in exts:
                    category = cat
                    subcategory = subcat_name
                    break
        elif isinstance(subcats, list):
            if ext in subcats:
                category = cat
                break
    return json.dumps({
        "file_path": file_path,
        "extension": ext,
        "supported": supported,
        "category": category,
        "subcategory": subcategory
    }, indent=2)

if __name__ == "__main__":
    app.run()
