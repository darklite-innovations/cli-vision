import json
from pathlib import Path
from vision_mcp import inspect_image, extract_video_frames, image_ascii_preview
from vision_mcp import analyze_image_colors, detect_edges, detect_qr_codes
from vision_mcp import analyze_image_stats, compare_images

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

        print("\n=== analyze_image_colors ===")
        res_colors = analyze_image_colors(img_path)
        data_colors = json.loads(res_colors)
        print(f"Dominant colors: {len(data_colors.get('dominant_colors', []))}")
        print(f"Average color: {data_colors.get('average_color', {}).get('hex')}")

        print("\n=== detect_edges ===")
        res_edges = detect_edges(img_path)
        data_edges = json.loads(res_edges)
        print(f"Edge density: {data_edges.get('edge_density')}")
        print(f"Edge pixels: {data_edges.get('edge_pixel_count')}")

        print("\n=== detect_qr_codes ===")
        res_qr = detect_qr_codes(img_path)
        data_qr = json.loads(res_qr)
        print(f"QR codes found: {data_qr.get('count')}")

        print("\n=== analyze_image_stats ===")
        res_stats = analyze_image_stats(img_path)
        data_stats = json.loads(res_stats)
        print(json.dumps(data_stats, indent=2))

    vid_path = "/home/gg/2024-06-21 09-41-26.mkv"
    if Path(vid_path).exists():
        print(f"\nTesting frame extraction of video: {vid_path}")
        res_vid = extract_video_frames(vid_path, interval_seconds=5, max_frames=1)
        vid_data = json.loads(res_vid)
        print(f"Extracted {len(vid_data.get('frames', []))} frame")

    # Test compare_images with itself
    print("\n=== compare_images (self-compare) ===")
    res_comp = compare_images(img_path, img_path)
    data_comp = json.loads(res_comp)
    print(f"MSE: {data_comp.get('mse')}, Different pixels: {data_comp.get('different_pixels')}")

if __name__ == "__main__":
    test()
