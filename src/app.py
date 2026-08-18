"""
app.py — ALM Backend API (FastAPI)
Run: uvicorn app:app --reload --port 8000
"""

import os, sys, io, base64, tempfile
import numpy as np
import soundfile as sf
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq
from gtts import gTTS

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from encoder      import transcribe_audio, load_audio_from_bytes
from adapter      import build_llm_context
from actions      import execute_action
from music_module import play_song, stop_music, is_music_playing, get_current_song

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY","")
LLM_MODEL    = os.getenv("LLM_MODEL","llama-3.1-8b-instant")
SAMPLE_RATE  = 16000

groq_client = Groq(api_key=GROQ_API_KEY)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def query_llm(context_str: str) -> str:
    r = groq_client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role":"system","content":(
                "You are ALM — a Native Audio Language Model voice assistant like Jarvis. "
                "You understand speech AND acoustic environment (crying, alarms, noise). "
                "Be concise, smart, friendly. Max 2-3 sentences. "
                "If user wants music say: Playing [song name] for you. "
                "If user says stop music say: Stopping music now. "
                "For calculator say: Opening calculator. "
                "For Google say: Searching Google for [query]. "
                "For timer say: Setting timer for X minutes."
            )},
            {"role":"user","content":context_str}
        ],
        temperature=0.7, max_tokens=150,
    )
    return r.choices[0].message.content.strip()

def tts_base64(text: str) -> str:
    tts = gTTS(text=text, lang="en", slow=False)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()

def detect_music_intent(text: str):
    t = text.lower().strip()
    if any(k in t for k in ["stop music","stop song","pause music","pause","stop playing","mute music"]):
        return "STOP"
    if any(k in t for k in ["play ","play song","play music","put on","listen to"]):
        for kw in ["listen to ","put on ","play song ","play music ","play "]:
            if kw in t:
                idx  = t.index(kw) + len(kw)
                song = text[idx:idx+60].split(".")[0].split(",")[0].strip()
                if song and len(song) > 1:
                    return song
        return "top hindi songs"
    return None

@app.post("/api/process")
async def process(audio: UploadFile = File(None), text: str = Form("")):
    transcript = text.strip()
    encoder_output = None
    action_result  = None

    # Transcribe audio if provided
    if audio and audio.filename:
        raw = await audio.read()
        try:
            audio_np = load_audio_from_bytes(raw)
            encoder_output = transcribe_audio(audio_np)
            transcript = encoder_output.get("transcript","") or text.strip()
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    if not transcript:
        return JSONResponse({"error":"no_input"}, status_code=400)

    # Music fast path
    music_intent = detect_music_intent(transcript)
    if music_intent == "STOP":
        stop_music()
        reply = "Music stopped!"
        action_result = "⏹ Music stopped"
    elif music_intent:
        result = play_song(music_intent)
        reply  = f"Playing {music_intent} for you!"
        action_result = result
    else:
        context_str = build_llm_context(encoder_output) if encoder_output else f"[USER TRANSCRIPT]\n{transcript}"
        reply = query_llm(context_str)
        # Check LLM reply for actions
        mi = detect_music_intent(reply)
        if mi and mi != "STOP":
            action_result = play_song(mi)
        elif "stopping music" in reply.lower():
            stop_music()
            action_result = "⏹ Music stopped"
        else:
            action_result = execute_action(reply)

    # Generate TTS
    tts_audio = None
    try:
        clean = reply.replace("**","").replace("*","")
        tts_audio = tts_base64(clean)
    except: pass

    return JSONResponse({
        "transcript":    transcript,
        "reply":         reply,
        "action":        action_result,
        "tts_audio":     tts_audio,
        "music_playing": is_music_playing(),
        "current_song":  get_current_song(),
    })

@app.post("/api/music/stop")
async def music_stop():
    stop_music()
    return {"status":"stopped"}

@app.post("/api/music/play")
async def music_play(query: str = Form(...)):
    result = play_song(query)
    return {"status": result}

@app.get("/api/status")
async def status():
    return {"music_playing": is_music_playing(), "current_song": get_current_song()}

@app.get("/", response_class=HTMLResponse)
async def index():
    return open(os.path.join(SRC_DIR, "index.html"), encoding="utf-8").read()