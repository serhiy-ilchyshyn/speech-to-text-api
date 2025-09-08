from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from pydantic import BaseModel
import whisper
import os
import shutil
from typing import Optional
from transcribe import whisper_transcribe_audio

# Setting up FastAPI
app = FastAPI(title="Whisper Transcription API")

# JWT settings
SECRET_KEY = "api-speech-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password encryption
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# User model
class User(BaseModel):
    username: str
    password: Optional[str] = None
    hashed_password: Optional[str] = None

# Token model
class Token(BaseModel):
    access_token: str
    token_type: str

# Fake user DB
fake_users_db = {
    "speech_user": {
        "username": "speech_user",
        "hashed_password": pwd_context.hash("qwerty123"),  # Пароль: password123
    }
}


# Verification password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Get user method
def get_user(username: str):
    if username in fake_users_db:
        user_dict = fake_users_db[username]
        return User(**user_dict)
    return None


def authenticate_user(username: str, password: str):
    user = get_user(username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

# JWT token creation method
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Receiving user from current token
async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(username)
    if user is None:
        raise credentials_exception
    return user

# Endpoint for getting token
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# Endpoint for uploading audio and transcribe
@app.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    try:
        # Check file format
        if not file.filename.__contains__("audio"):
            raise HTTPException(status_code=400, detail="File must be an audio file")

        # Save temporary file
        temp_file_path = f"/tmp/temp_{file.filename}"
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # # Download Whisper model
        # model = whisper.load_model("small")
        #
        # # Transcribe audio
        # result = model.transcribe(temp_file_path)
        #
        # # Remove tmp file
        # os.remove(temp_file_path)
        #
        # return {"transcript": result["text"], "language": result["language"]}

        return whisper_transcribe_audio(temp_file_path)

    except Exception as e:
        # Removing tmp file in case of error
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")

# Run server (for local testing)
# uvicorn main:app --reload