import whisper
import os



def whisper_transcribe_audio(temp_file_path: str):
    # Save temporary file

    # Download Whisper model
    model = whisper.load_model("small")

    # Transcribe audio
    result = model.transcribe(audio=temp_file_path)

    # Remove tmp file
    os.remove(temp_file_path)

    return {"transcript": result["text"], "language": result["language"]}