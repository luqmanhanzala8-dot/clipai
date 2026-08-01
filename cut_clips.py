import json
import os
import subprocess

INPUT_VIDEO = "input.mp4"  # Make sure your original video file name matches this!
OUTPUT_DIR = "output_clips"

# 1. Verify input file and clips exist
if not os.path.exists(INPUT_VIDEO):
    print(f"❌ Error: Could not find '{INPUT_VIDEO}'. Make sure your video is named 'input.mp4' in this folder.")
    exit()

if not os.path.exists("selected_clips.json"):
    print("❌ Error: 'selected_clips.json' not found!")
    exit()

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open("selected_clips.json", "r", encoding="utf-8") as f:
    data = json.load(f)

clips = data.get("clips", [])

print(f"🎬 Found {len(clips)} clips to cut. Starting FFmpeg...\n")

# 2. Extract each clip using FFmpeg
for index, clip in enumerate(clips, start=1):
    start_time = clip["start"]
    duration = clip["end"] - clip["start"]
    title_clean = "".join(c for c in clip['title'] if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    
    output_filename = os.path.join(OUTPUT_DIR, f"clip_{index}_{title_clean}.mp4")
    
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(start_time),
        "-i", INPUT_VIDEO,
        "-t", str(duration),
        "-c:v", "libx264",
        "-c:a", "aac",
        output_filename
    ]
    
    print(f"✂️ Cutting Clip {index}: '{clip['title']}' ({start_time}s -> {clip['end']}s)...")
    result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    if result.returncode == 0:
        print(f"   ✅ Saved: {output_filename}\n")
    else:
        print(f"   ❌ Failed to cut clip {index}.\n")

print(f"🎉 All done! Check your clips in the '{OUTPUT_DIR}' folder.")