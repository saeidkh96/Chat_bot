from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, TypedDict

DEFAULT_MODEL = "llama3.1"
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
    messages: list[dict[str, str]] = field(default_factory=list)
    last_parrot: Parrot | None = None
    turn_index: int = 0


def choose_next_parrot(last: Parrot | None) -> Parrot:
    parrots: list[Parrot] = ["Socratic", "Cynical", "Eclectic", "Aristotelian"]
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


PARROT_RE = re.compile(
    r"PARROT:\s*(Socratic|Cynical|Eclectic|Aristotelian)", re.IGNORECASE
)
TEXT_RE = re.compile(r"TEXT:\s*(.+)", re.IGNORECASE | re.DOTALL)


def parse_parrot_response(raw: str, fallback_parrot: Parrot) -> tuple[Parrot, str]:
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

    if not any(mark in text for mark in ("?", "؟", "？")):
        text += " What is your main reason for that?"

    return parrot, text


def resolve_ollama() -> str:
    """Respect explicit configuration, then check PATH and the Windows installer."""
    override = os.getenv("OLLAMA_EXE", "").strip()
    if override:
        executable = shutil.which(os.path.expanduser(override))
        if not executable:
            raise FileNotFoundError("OLLAMA_EXE does not point to an executable.")
        return executable

    executable = shutil.which("ollama")
    if executable:
        return executable
    local = os.getenv("LOCALAPPDATA")
    if local:
        candidate = Path(local) / "Programs" / "Ollama" / "ollama.exe"
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError("Install Ollama or set OLLAMA_EXE to its executable path.")


def llm_chat(messages: list[dict[str, str]]) -> str:
    model = os.getenv("OLLAMA_MODEL", "").strip() or DEFAULT_MODEL
    prompt = "".join(f"{m['role'].upper()}:\n{m['content']}\n\n" for m in messages)

    # Force UTF-8 decoding to avoid Windows cp1252 UnicodeDecodeError
    result = subprocess.run(
        [resolve_ollama(), "run", model],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    response = result.stdout.strip()
    if not response:
        raise ValueError("Ollama returned an empty response.")
    return response


def parrot_turn(state: DialogueState, user_text: str) -> TurnLog:
    # Commit a turn only after a successful response.
    messages = state.messages.copy() or [{"role": "system", "content": SYSTEM_PROMPT}]
    next_parrot = choose_next_parrot(state.last_parrot)
    messages.append(
        {
            "role": "user",
            "content": build_controller_message(user_text, next_parrot),
        }
    )
    raw = llm_chat(messages)
    parrot, text = parse_parrot_response(raw, fallback_parrot=next_parrot)
    assistant_msg = f"PARROT: {parrot}\nTEXT: {text}"
    messages.append({"role": "assistant", "content": assistant_msg})
    state.messages = messages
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


def save_dialogue(logs: list[TurnLog]) -> Path:
    """Use the original filename when available and never overwrite a session."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = Path("parrot_dialogue_log.json")
    index = 0
    while True:
        try:
            with path.open("x", encoding="utf-8") as file:
                json.dump(logs, file, indent=2, ensure_ascii=False)
            return path
        except FileExistsError:
            index += 1
            path = Path(f"parrot_dialogue_log_{stamp}_{index}.json")


def run_cli() -> int:
    state = DialogueState()
    logs: list[TurnLog] = []
    print("Reasonable Parrots (Ollama). Type 'exit' to quit.\\n")
    status = 0
    try:
        while True:
            user = input("You: ").strip()
            if user.lower() in {"exit", "quit"}:
                break
            if not user:
                continue
            result = parrot_turn(state, user)
            logs.append(result)
            print(f"\\n{result['parrot']}: {result['text']}\\n")
    except (EOFError, KeyboardInterrupt):
        print()
    except subprocess.CalledProcessError as error:
        print(
            f"Ollama exited with code {error.returncode}. "
            "Check the local service and verify OLLAMA_MODEL with 'ollama list'.",
            file=sys.stderr,
        )
        status = 1
    except (OSError, ValueError) as error:
        print(f"Could not complete the turn. {error}", file=sys.stderr)
        status = 1

    if logs:
        try:
            path = save_dialogue(logs)
        except OSError as error:
            print(f"Could not save the dialogue. {error}", file=sys.stderr)
            return 1
        print(f"Dialogue saved to {path}")
    return status


if __name__ == "__main__":
    raise SystemExit(run_cli())
