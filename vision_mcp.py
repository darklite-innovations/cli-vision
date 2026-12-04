from mcp.server.mcpserver import MCPServer
import base64
import json
import mimetypes
from pathlib import Path
import cv2
from PIL import Image
import numpy as np
import io

app = MCPServer(
    name="cli-vision-bridge",
    version="1.0.0",
    description="Allows CLI agents to see and analyze media files."
)

@app.tool(
    name="inspect_image",
    description="Inspect an image: returns dimensions, format, file size, and a base64 data URI."
)
def inspect_image(image_path: str, max_dimension: int = 1024) -> str:
    path = Path(image_path).expanduser().resolve()
    if not path.exists():
        return json.dumps({"error": f"File not found: {path}"})
    
    file_size = path.stat().st_size
    mime_type, _ = mimetypes.guess_type(str(path))
    mime_type = mime_type or "image/jpeg"

    try:
        with Image.open(path) as img:
            width, height = img.size
            if max(width, height) > max_dimension:
                img.thumbnail((max_dimension, max_dimension))
            
            buffered = io.BytesIO()
            img.save(buffered, format=img.format if img.format else "JPEG")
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
        with Image.open(path) as img:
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

if __name__ == "__main__":
    app.run()
