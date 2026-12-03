from __future__ import annotations
import re
import unicodedata

WORDS = {"zero":"0", "oh":"0", "one":"1", "two":"2", "three":"3", "four":"4", "five":"5", "six":"6", "seven":"7", "eight":"8", "nine":"9"}
HOMOGLYPHS = str.maketrans({"\uFF2F":"0", "\uFF10":"0", "\uFF11":"1", "\uFF29":"1", "\uFF4C":"1", "\u0417":"3", "\u0437":"3", "\uFF15":"5", "\uFF33":"5", "\uFF22":"8"})

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(HOMOGLYPHS).lower()
    def replace_word(match): return WORDS.get(match.group(0), match.group(0))
    text = re.sub(r"\b(?:double|triple)\s+(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)\b", lambda m: " ".join([WORDS.get(m.group(0).split()[1])] * (2 if m.group(0).startswith("double") else 3)), text)
    text = re.sub(r"\b(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)\b", replace_word, text)
    return re.sub(r"[^a-z0-9@._-]+", " ", text).strip()

def agent_windows(events, turns=2):
    """Return normalized consecutive agent utterance windows (customer breaks a window)."""
    run = []
    for idx, event in enumerate(events):
        if event.role != "agent":
            run = []; continue
        run.append((idx, normalize(event.text)))
        if len(run) > turns: run.pop(0)
        yield tuple(run)
