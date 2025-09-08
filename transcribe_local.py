import ssl
import whisper

if __name__ == '__main__':

    ssl._create_default_https_context = ssl._create_unverified_context
    model = whisper.load_model("small")
    result = model.transcribe("/Users/serhiy.ilchyshyngmail.com/PycharmProjects/speech-to-text-api/resources/test_audio.m4a")

    # Виведи текст
    print(result["text"])

