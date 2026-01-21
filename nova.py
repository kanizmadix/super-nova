"""Nova voice assistant entry point."""
from engine.recorder import Recorder
from engine.stt import STT
from engine.tts import TTS
from engine.wake import WakeWord
from actions import dispatch


def main():
    rec = Recorder()
    stt = STT()
    tts = TTS()
    wake = WakeWord()
    print("Nova starting; say the wake word")
    while True:
        audio = rec.record_segment()
        text = stt.transcribe(audio)
        if wake.contains(text):
            tts.speak("Yes?")
            audio = rec.record_segment()
            cmd = stt.transcribe(audio)
            dispatch(cmd)


if __name__ == "__main__":
    main()
