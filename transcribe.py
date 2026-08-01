import whisper
import json
import os

print("Loading Whisper AI model... (this takes a moment)")
model = whisper.load_model("base")

# Path to sample video in uploads folder
video_path = os.path.join("uploads", "sample.mp4")

if not os.path.exists(video_path):
    print(f"\n❌ Error: Please put a video named 'sample.mp4' inside the 'uploads' folder!")
else:
    print("\n🎧 Listening to video and writing down spoken words...")
    result = model.transcribe(video_path)

    # Save transcript with timestamps into a JSON file
    transcript_data = []
    for segment in result["segments"]:
        transcript_data.append({
            "start": round(segment["start"], 2),
            "end": round(segment["end"], 2),
            "text": segment["text"].strip()
        })

    with open("transcript.json", "w", encoding="utf-8") as f:
        json.dump(transcript_data, f, indent=2)

    print("\n✅ Success! Saved speech timestamps to 'transcript.json'")