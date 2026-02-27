#!/usr/bin/env python3
"""Nova — single-file runnable voice agent."""

from __future__ import annotations

import os
import sys
import traceback

# Make sure local imports work no matter where we're invoked from.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from engine.recorder import ContinuousRecorder
from engine.stt import WhisperSTT
from engine.tts import speak
from engine.wake import has_wake_word

# ---- Action handler: prefer external actions.py, else local fallback. ----
try:
    from actions import handle_command  # type: ignore
except Exception:
    def handle_command(cmd: str) -> str:  # type: ignore[misc]
        c = (cmd or "").lower().strip()
        if not c:
            return "I didn't catch that."
        if "time" in c:
            from datetime import datetime
            return f"It's {datetime.now().strftime('%I:%M %p')}"
        if "date" in c or "day" in c:
            from datetime import datetime
            return f"Today is {datetime.now().strftime('%A, %B %d, %Y')}"
        if "hello" in c or "hi" in c or "hey" in c:
            return "Hello! How can I help you?"
        if "goodbye" in c or "bye" in c or "exit" in c or "quit" in c:
            return "Goodbye!"
        if "thank" in c:
            return "You're welcome."
        if "your name" in c or "who are you" in c:
            return "I'm Nova, your voice assistant."
        return f"I heard you say: {cmd}, but the action engine isn't loaded yet."


BANNER = r"""
   _   _    ___   __   __    _
  | \ | |  / _ \  \ \ / /   / \
  |  \| | | | | |  \ V /   / _ \
  | |\  | | |_| |   | |   / ___ \
  |_| \_|  \___/    |_|  /_/   \_\
        Open-source voice assistant
"""


def print_banner() -> None:
    print(BANNER)


def main() -> int:
    print_banner()
    speak("Nova online. Say hey nova, then your command.")

    try:
        recorder = ContinuousRecorder()
    except Exception as e:
        print(f"❌ Could not init microphone: {e}")
        traceback.print_exc()
        return 2

    stt = WhisperSTT()

    with recorder:
        recorder.calibrate(1.0)
        while True:
            try:
                audio = recorder.listen_for_speech()
                text = stt.transcribe(audio)
                if not text:
                    continue
                print(f"💭 Heard: {text}")

                matched, command = has_wake_word(text)
                if not matched:
                    continue

                if not command:
                    speak("Yes?")
                    audio = recorder.listen_for_speech()
                    command = stt.transcribe(audio)
                    if not command:
                        speak("I didn't catch that.")
                        continue

                print(f"🧠 Command: {command}")
                # Strip a leading wake word in case it got repeated
                _m, stripped = has_wake_word(command)
                if _m and stripped:
                    command = stripped

                response = handle_command(command)
                if response:
                    speak(response)

                if any(w in command.lower() for w in ("goodbye", "exit", "quit")):
                    break

            except KeyboardInterrupt:
                speak("Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                traceback.print_exc()
                try:
                    speak("Sorry, something went wrong.")
                except Exception:
                    pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# tweak
