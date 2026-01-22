"""Push-to-talk client."""
from engine.recorder import Recorder
from engine.stt import STT


def main():
    rec = Recorder()
    stt = STT()
    print("Hold space to talk")


if __name__ == "__main__":
    main()
