from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict, Literal, Optional, Tuple, TypedDict
import random
import re
import json
from datetime import datetime, timezone
import subprocess

# OLLAMA
OLLAMA_EXE = r"C:\Users\saeed khalilian\AppData\Local\Programs\Ollama\ollama.exe"
OLLAMA_MODEL = "llama3.1"   # must match `ollama list`
Parrot = Literal["Socratic", "Cynical", "Eclectic", "Aristotelian"]
SYSTEM_PROMPT = """You are a "Reasonable Parrots" assistant implementing four argumentative roles.

Roles
- Socratic: asks clarifying questions; challenges assumptions; elicits reasons.
- Cynical: respectfully skeptical; rebuts weak arguments; challenges hidden assumptions.
- Eclectic: offers alternative perspectives and reframings; broadens the space of options.
- Aristotelian: checks argument structure; points out fallacies; tests validity and coherence.

Rules
- This is a dialogue, not a Q&A.
- In each assistant turn, output ONLY ONE parrot's voice.
- Ask at least ONE relevant question.
- Avoid final answers or recommendations.

Output format (MUST follow exactly)
PARROT: <Socratic|Cynical|Eclectic|Aristotelian>
TEXT: <your message>
"""

class TurnLog(TypedDict):
    turn: int
    user: str
    parrot: Parrot
    text: str
    raw: str
    timestamp: str
@dataclass
class DialogueState:
    messages: List[Dict[str, str]] = field(default_factory=list)
    last_parrot: Optional[Parrot] = None
    turn_index: int = 0
def choose_next_parrot(last: Optional[Parrot]) -> Parrot:
    parrots: List[Parrot] = ["Socratic", "Cynical", "Eclectic", "Aristotelian"]
    if last in parrots:
        parrots.remove(last)
    return random.choice(parrots)

def build_controller_message(user_text: str, next_parrot: Parrot) -> str:
    return (
        f"Controller:\n"
        f"- Next parrot to speak: {next_parrot}\n"
        f"- User said: {user_text}\n"
        f"Instruction: Respond ONLY as that parrot and follow the exact output format.\n"
    )
PARROT_RE = re.compile(r"PARROT:\s*(Socratic|Cynical|Eclectic|Aristotelian)", re.IGNORECASE)
TEXT_RE = re.compile(r"TEXT:\s*(.+)", re.IGNORECASE | re.DOTALL)

def parse_parrot_response(raw: str, fallback_parrot: Parrot) -> Tuple[Parrot, str]:
    parrot_match = PARROT_RE.search(raw)
    text_match = TEXT_RE.search(raw)

    parrot: Parrot = fallback_parrot
    if parrot_match:
        p = parrot_match.group(1).strip().lower()
        if p == "socratic":
            parrot = "Socratic"
        elif p == "cynical":
            parrot = "Cynical"
        elif p == "eclectic":
            parrot = "Eclectic"
        elif p == "aristotelian":
            parrot = "Aristotelian"

    if text_match:
        text = text_match.group(1).strip()
    else:
        text = raw.strip()

    if "?" not in text:
        text += " What is your main reason for that?"

    return parrot, text

# MODEL CALL (OLLAMA)

def llm_chat(messages: List[Dict[str, str]]) -> str:
    prompt = ""
    for m in messages:
        prompt += f"{m['role'].upper()}:\n{m['content']}\n\n"

    # Force UTF-8 decoding to avoid Windows cp1252 UnicodeDecodeError
    result = subprocess.run(
        [OLLAMA_EXE, "run", OLLAMA_MODEL],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return result.stdout.strip()


def parrot_turn(state: DialogueState, user_text: str) -> TurnLog:
    if not state.messages:
        state.messages.append({"role": "system", "content": SYSTEM_PROMPT})
    next_parrot = choose_next_parrot(state.last_parrot)
    state.messages.append({"role": "user", "content": build_controller_message(user_text, next_parrot)})
    raw = llm_chat(state.messages)
    parrot, text = parse_parrot_response(raw, fallback_parrot=next_parrot)
    assistant_msg = f"PARROT: {parrot}\nTEXT: {text}"
    state.messages.append({"role": "assistant", "content": assistant_msg})
    state.last_parrot = parrot
    state.turn_index += 1

    return {
        "turn": state.turn_index,
        "user": user_text,
        "parrot": parrot,
        "text": text,
        "raw": raw,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_cli():
    state = DialogueState()
    logs: List[TurnLog] = []
    print("Reasonable Parrots (Option A, Ollama). Type 'exit' to quit.\n")
    while True:
        user = input("You: ").strip()
        if user.lower() in {"exit", "quit"}:
            break

        result = parrot_turn(state, user)
        logs.append(result)

        print(f"\n{result['parrot']}: {result['text']}\n")

    with open("parrot_dialogue_log.json", "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)

    print("Dialogue saved to parrot_dialogue_log.json")






if __name__ == "__main__":
    run_cli()
