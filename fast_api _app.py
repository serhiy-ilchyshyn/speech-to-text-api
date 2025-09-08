from fastapi import Depends, FastAPI, HTTPException, UploadFile, File
from faster_whisper import WhisperModel
import ssl
import whisper
import shutil
import os
from fastapi.security import OAuth2PasswordRequestForm
from auth import verify_token, create_access_token


app = FastAPI(title="Whisper Transcription API")

# Завантаж модель (можна конфігурація через env vars)
#ssl._create_default_https_context = ssl._create_unverified_context
model = whisper.load_model("small")
#model_size = os.environ.get("WHISPER_MODEL", "base")  # За замовчуванням large-v3
#model = WhisperModel(model_size, device="cuda", compute_type="float16")  # GPU прискорення прискорення


@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # Check login/password
    if form_data.username == "admin" and form_data.password == "password":
        token = create_access_token({"sub": form_data.username})
        return {"access_token": token, "token_type": "bearer"}
    raise HTTPException(status_code=400, detail="Invalid credentials")


@app.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    #token: dict = Depends(verify_token),
    language: str = "uk"  # За замовчуванням українська
):
    # Save tmp file
    temp_path = f"/tmp/{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Transcribe
    segments, info = model.transcribe(temp_path, language=language, beam_size=5)
    transcription = " ".join([segment.text for segment in segments])
    
    # Remove tmp file
    os.remove(temp_path)
    
    return {
        "transcription": transcription,
        "detected_language": info.language,
        "duration": info.duration
    }