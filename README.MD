
---

## 📁 Структура проєкту

```
project/
│
├── main.py               # Основний API
├── auth.py               # Логіка автентифікації
├── transcribe.py         # Скрипт транскрипції
├── models.py             # Моделі даних
├── requirements.txt      # Залежності
└── Dockerfile            # Docker конфіг
```

---

## 🔐 `auth.py` — OAuth2 + JWT

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from datetime import datetime, timedelta

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
```

---

## 🎙️ `transcribe.py` — Транскрипція

```python
def transcribe_audio(file_path: str) -> str:
    ssl._create_default_https_context = ssl._create_unverified_context
    model = whisper.load_model("small")
    result = model.transcribe("/Users/serhiy.ilchyshyngmail.com/PycharmProjects/speech-to-text-api/resources/test_audio.m4a")

    print(result["text"])
    return result
```

---

## 🚀 `main.py` — API

```python
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException
from auth import verify_token, create_access_token
from transcribe import transcribe_audio
from fastapi.security import OAuth2PasswordRequestForm

app = FastAPI()

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # Тут має бути перевірка логіна/пароля
    if form_data.username == "admin" and form_data.password == "password":
        token = create_access_token({"sub": form_data.username})
        return {"access_token": token, "token_type": "bearer"}
    raise HTTPException(status_code=400, detail="Invalid credentials")

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...), token: dict = Depends(verify_token)):
    contents = await file.read()
    temp_path = f"/tmp/{file.filename}"
    with open(temp_path, "wb") as f:
        f.write(contents)
    result = transcribe_audio(temp_path)
    return {"text": result}
```

----
Інтеграція Whisper з підтримкою GPU у Docker-образ:

- Встановлення **CUDA**, **ffmpeg**, **Python**, **Whisper**, **Torch з підтримкою GPU**
- Підготовка середовище для запуску FastAPI

---

## 🐳 `Dockerfile` для Whisper + GPU

```Dockerfile
# Базовий образ з CUDA 11.8 і Python
FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu20.04

# Встановлення системних залежностей
RUN apt-get update && apt-get install -y \
    ffmpeg \
    python3 \
    python3-pip \
    python3-venv \
    git \
    && apt-get clean

# Створення робочої директорії
WORKDIR /app

# Копіювання проєкту
COPY . /app

# Створення віртуального середовища
RUN python3 -m venv whisper-env
ENV PATH="/app/whisper-env/bin:$PATH"

# Встановлення Python-залежностей
RUN pip install --upgrade pip && \
    pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cu118 && \
    pip install openai-whisper fastapi uvicorn python-jose

# Вказати порт
EXPOSE 80

# Запуск FastAPI (або замініть на ваш скрипт)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "80"]
```

---

## 📌 Важливо

- Цей Dockerfile **вимагає запуску на хості з GPU**.
- Потрібно використовувати **NVIDIA Container Toolkit** на хості:
  ```bash
  sudo apt install -y nvidia-container-toolkit
  sudo systemctl restart docker
  ```

- Запуск контейнера:
  ```bash
  docker build -t whisper-api .
  docker run --gpus all -p 80:80 whisper-api
  ```

--------
Щоб задеплоїти Docker-контейнер з Whisper + GPU у **Azure Kubernetes Service (AKS)**, потрібно пройти наступні кроки :

---

## 🚀 1. Підготовка Azure Kubernetes Service (AKS)

### 🔹 Створіть кластер з GPU

```bash
az aks create \
  --resource-group myResourceGroup \
  --name whisperAksCluster \
  --node-count 1 \
  --enable-addons monitoring \
  --generate-ssh-keys \
  --node-vm-size Standard_NC6s_v3 \
  --aks-custom-headers UseGPUDedicatedVHD=true
```

> `Standard_NC6s_v3` — GPU-інстанс з NVIDIA Tesla V100.

---

## 🔹 2. Встановіть NVIDIA GPU драйвери в кластері

```bash
kubectl create -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.0/nvidia-device-plugin.yml
```

---

## 🐳 3. Завантажте Docker-образ у Azure Container Registry (ACR)

### 🔹 Створіть ACR:

```bash
az acr create --resource-group myResourceGroup --name whisperacr --sku Basic
```

### 🔹 Увійдіть у реєстр:

```bash
az acr login --name whisperacr
```

### 🔹 Побудуйте та завантажте образ:

```bash
docker tag whisper-api whisperacr.azurecr.io/whisper-api:latest
docker push whisperacr.azurecr.io/whisper-api:latest
```

---

## 📦 4. Деплой у AKS

### 🔹 `deployment.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: whisper-api
spec:
  replicas: 1
  selector:
    matchLabels:
      app: whisper-api
  template:
    metadata:
      labels:
        app: whisper-api
    spec:
      containers:
      - name: whisper-api
        image: whisperacr.azurecr.io/whisper-api:latest
        ports:
        - containerPort: 80
        resources:
          limits:
            nvidia.com/gpu: 1
      nodeSelector:
        "kubernetes.io/arch": amd64
        "kubernetes.io/os": linux
```

### 🔹 `service.yaml`

```yaml
apiVersion: v1
kind: Service
metadata:
  name: whisper-api-service
spec:
  type: LoadBalancer
  selector:
    app: whisper-api
  ports:
    - protocol: TCP
      port: 80
      targetPort: 80
```

---

## ⚙️ 5. Деплой у кластер

```bash
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

Після кількох хвилин ви отримаєте **публічну IP-адресу**:

```bash
kubectl get service whisper-api-service
```

---

## ✅ Готово!

Тепер ваш Whisper API з GPU працює в Azure Kubernetes Service.

--------

## 📦 `requirements.txt`

```
fastapi~=0.116.1
uvicorn
python-jose~=3.5.0
openai-whisper
torch
```


---

## ☁️ Розгортання в Azure

1. Створіть **Azure App Service** або **Azure Container App**.
2. Завантажте Docker-образ у **Azure Container Registry**.
3. Налаштування змінних середовища (наприклад, `SECRET_KEY`).
4. Встановити HTTPS і авторизацію через Azure AD(опційно).

---
