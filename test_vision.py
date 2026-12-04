import json
from pathlib import Path
from vision_mcp import inspect_image, extract_video_frames, image_ascii_preview

def test():
    img_path = "/home/gg/aruco_bookmark.png"
    if Path(img_path).exists():
        print(f"Testing inspection of image: {img_path}")
        res = inspect_image(img_path)
        data = json.loads(res)
        print(json.dumps({k: v for k, v in data.items() if k != "data_uri"}, indent=2))
        
        print("\nTesting ASCII preview:")
        res_ascii = image_ascii_preview(img_path, width=40)
        ascii_data = json.loads(res_ascii)
        print(ascii_data.get("ascii", "Error in ASCII"))

    vid_path = "/home/gg/2024-06-21 09-41-26.mkv"
    if Path(vid_path).exists():
        print(f"\nTesting frame extraction of video: {vid_path}")
        res_vid = extract_video_frames(vid_path, interval_seconds=5, max_frames=1)
        vid_data = json.loads(res_vid)
        print(f"Extracted {len(vid_data.get('frames', []))} frame")

if __name__ == "__main__":
    test()
