import json
import os
import shutil
import subprocess
import whisper
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from groq import Groq

# Safely retrieve Groq API key from environment variables
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

app = FastAPI(title="ClipAI API")

# Allow web browsers/websites to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "output_clips"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Using 'tiny' model for maximum speed
print("⏳ Loading Fast Whisper Model ('tiny')...")
model = whisper.load_model("tiny")
print("✅ Fast Whisper Model Loaded!")

@app.get("/")
def home():
    return {"status": "ClipAI Backend is Running!"}

@app.post("/process-video/")
async def process_video(file: UploadFile = File(...)):
    # 1. Save uploaded video
    video_path = os.path.join(UPLOAD_DIR, file.filename)
    print(f"\n--------------------------------------------------")
    print(f"📥 1/4 Uploading & saving video: {file.filename}...")
    with open(video_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 2. Transcribe Video
    print(f"🗣️ 2/4 Transcribing video with Whisper...")
    result = model.transcribe(video_path, fp16=False)
    segments = [
        {"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
        for s in result.get("segments", [])
    ]
    print(f"✅ Transcription done! Found {len(segments)} text segments.")

    # 3. Find Viral Clips using Groq AI
    print(f"🤖 3/4 Sending transcript to Groq AI to select viral clips...")
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    You are an expert short-form video editor. Analyze this transcript with timestamps and select 1 to 3 of the most engaging segments (30 to 60 seconds each).

    Transcript:
    {json.dumps(segments, indent=2)}

    Return ONLY a JSON object formatted strictly like this:
    {{
      "clips": [
        {{
          "title": "Catchy Title",
          "start": 12.5,
          "end": 45.0,
          "reason": "Why engaging"
        }}
      ]
    }}
    """
    
    ai_response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    clips_data = json.loads(ai_response.choices[0].message.content)
    clips = clips_data.get("clips", [])
    print(f"✅ Groq AI selected {len(clips)} clip(s).")

    # 4. Cut Clips using FFmpeg
    print(f"✂️ 4/4 Cutting video clips with FFmpeg...")
    generated_files = []
    for idx, clip in enumerate(clips, start=1):
        start_time = clip["start"]
        duration = clip["end"] - clip["start"]
        safe_title = "".join(c for c in clip['title'] if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
        out_filename = f"clip_{idx}_{safe_title}.mp4"
        out_path = os.path.join(OUTPUT_DIR, out_filename)

        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start_time),
            "-i", video_path,
            "-t", str(duration),
            "-c:v", "libx264", "-c:a", "aac",
            out_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        generated_files.append({
            "title": clip["title"],
            "reason": clip["reason"],
            "download_url": f"/download/{out_filename}"
        })

    print(f"🎉 All done! Sending results to web page.\n--------------------------------------------------")

    return {
        "status": "success",
        "total_clips": len(generated_files),
        "clips": generated_files
    }

@app.get("/download/{filename}")
def download_clip(filename: str):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="video/mp4", filename=filename)
    return {"error": "File not found"}