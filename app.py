import os
import json
import shutil
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from groq import Groq

app = FastAPI()

# Enable CORS for frontend requests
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

# Helper function using Groq API for Whisper transcription
def transcribe_with_groq(file_path: str):
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY environment variable not set")
    
    client = Groq(api_key=api_key)
    
    with open(file_path, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=(file.name, file.read()),
            model="whisper-large-v3",
            response_format="verbose_json",
        )
    return transcription.text if hasattr(transcription, 'text') else str(transcription)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "ClipAI Backend is running!"}

@app.post("/process-video/")
async def process_video(file: UploadFile = File(...)):
    try:
        # Save uploaded file
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Transcribe audio via Groq Whisper API
        transcript_text = transcribe_with_groq(file_path)
        
        return {
            "message": "Video processed successfully",
            "filename": file.filename,
            "transcript": transcript_text
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))