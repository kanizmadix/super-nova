#!/usr/bin/env python3
"""
Nova (multilingual edition).

Same architecture as nova.py but routes audio through the multilingual STT
and TTS backends. The active language starts as English and the user can
flip it on the fly with "switch to Hindi" / "speak in Tamil" etc.

Behaviour:
    1. Listen with engine.multi_stt.MultilingualSTT
    2. Detect the language of the incoming transcript (best-effort)
    3. If the active language is English, the existing wake-word gate applies.
       If the active language is Indic, treat every utterance as a command.
    4. Pre-translate Indic input to English so the regex pattern table still works.
    5. Run the command, translate the response back, and speak it via multi_tts.
"""

from __future__ import annotations

import os
import sys
import traceback


# Make local imports work regardless of cwd.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


BANNER = r"""
   _   _    ___   __   __    _
  | \ | |  / _ \  \ \ / /   / \
  |  \| | | | | |  \ V /   / _ \
  | |\  | | |_| |   | |   / ___ \
  |_| \_|  \___/    |_|  /_/   \_\
        Multilingual voice assistant
"""


def print_banner() -> None:
    print(BANNER)


# -----------------------------------------------------------------------------
# Helpers: install multilingual patterns into actions.PATTERNS at startup.
# -----------------------------------------------------------------------------
def _install_multilingual_patterns() -> int:
    try:
        import actions  # type: ignore
        from skills.multilingual import register_multilingual_patterns
        return register_multilingual_patterns(actions.PATTERNS)
    except Exception as e:
        print(f"[nova_indic] Could not register multilingual patterns: {e}",
              file=sys.stderr)
        return 0


def _maybe_translate(text: str, src: str, tgt: str) -> str:
    """Soft-translate text src -> tgt; return original on any failure."""
    if not text or src == tgt:
        return text
    try:
        from indic.translator import translate  # type: ignore
        return translate(text, src=src, tgt=tgt)
    except Exception:
        return text


# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------
def main() -> int:
    print_banner()
    print("🌐 Multilingual mode — supports English plus 22 Indian languages.")
    n_added = _install_multilingual_patterns()
    if n_added:
        print(f"   Registered {n_added} multilingual command patterns.")

    # Imports kept local so that import-time failures don't kill --help etc.
    from engine.recorder import ContinuousRecorder
    from engine.multi_stt import MultilingualSTT
    from engine.multi_tts import speak
    from engine.wake import has_wake_word
    from actions import handle_command
    from skills.multilingual import get_active_language

    try:
        recorder = ContinuousRecorder()
    except Exception as e:
        print(f"❌ Could not init microphone: {e}")
        traceback.print_exc()
        return 2

    stt = MultilingualSTT()

    speak("Nova multilingual mode online. Say hey nova, then your command.",
          language="en")

    with recorder:
        try:
            recorder.calibrate(1.0)
        except Exception:
            pass

        while True:
            try:
                active_lang = get_active_language()
                audio = recorder.listen_for_speech()

                text, detected_lang = stt.transcribe(
                    audio, language_hint=active_lang
                )
                if not text:
                    continue
                print(f"💭 [{detected_lang}] {text}")

                # English uses the wake-word gate; Indic mode is always-on.
                command = text
                if active_lang == "en":
                    matched, after = has_wake_word(text)
                    if not matched:
                        continue
                    if not after:
                        speak("Yes?", language="en")
                        audio = recorder.listen_for_speech()
                        after, detected_lang = stt.transcribe(
                            audio, language_hint=active_lang
                        )
                        if not after:
                            speak("I didn't catch that.", language="en")
                            continue
                    command = after

                # If the user is speaking in an Indic language, translate
                # the command to English so the regex table can match it.
                command_en = command
                if detected_lang and detected_lang != "en":
                    command_en = _maybe_translate(command, detected_lang, "en")
                    print(f"🌐 EN: {command_en}")

                print(f"🧠 Command: {command_en}")
                response_en = handle_command(command_en)

                # Translate response back if active language isn't English.
                if active_lang != "en":
                    response_out = _maybe_translate(response_en, "en", active_lang)
                else:
                    response_out = response_en

                if response_out:
                    speak(response_out, language=get_active_language())

                if any(w in command_en.lower()
                       for w in ("goodbye", "exit", "quit")):
                    break

            except KeyboardInterrupt:
                speak("Goodbye!", language=get_active_language())
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                traceback.print_exc()
                try:
                    speak("Sorry, something went wrong.", language="en")
                except Exception:
                    pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# note 5
# note 13
# note 21
# note 29
# note 37
# note 45
# note 53
# note 61
# note 69
# note 77
# note 85
# note 93
# note 101
# note 109
# note 117
# note 125
