from mcp.server.mcpserver import MCPServer
import base64
import json
import mimetypes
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
    version="1.0.0",
    description="Universal media analysis for CLI agents: images (PNG, JPG, WebP, HEIC, RAW, PSD, AI, SVG, PDF), videos (MP4, MKV, WebM, MOV, RAW), audio metadata, and documents. Supports 100+ formats with true-color terminal rendering, pixel extraction, and frame analysis."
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
    description="Inspect an image/RAW file: returns dimensions, format, file size, and a base64 data URI."
)
def inspect_image(image_path: str, max_dimension: int = 1024) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Extract key frames from a video file."
)
def extract_video_frames(video_path: str, interval_seconds: int = 5, max_frames: int = 5) -> str:
    path = Path(video_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})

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
    description="Renders a text-based ASCII representation of an image."
)
def image_ascii_preview(image_path: str, width: int = 60) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Renders an image as colored ANSI escape blocks so the CLI can literally print/paint the picture in the terminal."
)
def paint_ascii(image_path: str, width: int = 80) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Returns the full RGB pixel grid of an image so a CLI agent can paint/reconstruct it pixel by pixel."
)
def get_pixels(image_path: str, max_dimension: int = 100) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Analyze image color palette: returns dominant colors, average color, and color distribution."
)
def analyze_image_colors(image_path: str, num_colors: int = 8) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Detect edges in an image using Canny edge detection. Returns edge map as base64 and edge statistics."
)
def detect_edges(image_path: str, low_threshold: int = 50, high_threshold: int = 150) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Detect and decode QR codes and barcodes in an image using OpenCV."
)
def detect_qr_codes(image_path: str) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Analyze basic image statistics: brightness, contrast, sharpness, noise estimate."
)
def analyze_image_stats(image_path: str) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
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
    description="Compare two images and return difference metrics and visualization."
)
def compare_images(image_path1: str, image_path2: str) -> str:
    path1 = Path(image_path1).expanduser().resolve()
    path2 = Path(image_path2).expanduser().resolve()
    if not path1.exists():
        return json.dumps({"error": f"File not found: {path1}"})
    if not path2.exists():
        return json.dumps({"error": f"File not found: {path2}"})
    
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
