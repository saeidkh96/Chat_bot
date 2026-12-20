# Reasonable Parrots – Prompt-Based Argumentative Dialogue Prototype


This repository contains a **Python prototype** that operationalizes the idea of *Reasonable Parrots* through a **prompt-based, single-model dialogue setup**.  
The system implements four distinct **argumentative roles** (parrots) that interact with a human user to support **critical thinking and deliberation**, rather than providing direct answers.


The prototype is intentionally **conceptual and illustrative**, aligning with the position-paper nature of the project.


---


## Conceptual Background


Large Language Models (LLMs) are often optimized to deliver fast, fluent answers.  
In contrast, this prototype explores an alternative interaction design in which an LLM is conditioned to adopt **argumentative roles** inspired by argumentation theory.


Each role corresponds to a characteristic **dialogical move**:


- **Socratic Parrot** – asks clarifying questions and challenges assumptions  
- **Cynical Parrot** – expresses skepticism and questions weak or implicit reasoning  
- **Eclectic Parrot** – introduces alternative perspectives and reframings  
- **Aristotelian Parrot** – evaluates logical structure and highlights fallacies  


Only **one parrot speaks per turn**, ensuring focused interaction and avoiding information overload.


The system is designed to:
- keep the human user in control,
- encourage reflection and justification,
- avoid presenting final answers or recommendations.


---


## Architecture Overview



User input
↓
Parrot role selection (rotation)
↓
Role-constrained prompt
↓
Single LLM call (Ollama local model)
↓
One-parrot response (question-oriented)
↓
User continues the dialogue



The prototype uses **one local LLM instance** (via Ollama) and enforces role behavior purely through prompting.


---

## Run locally

Use Python 3.10 or later and install [Ollama](https://ollama.com/download). The script uses only the Python standard library. Start Ollama and run the following commands in the repository directory.

```bash
ollama pull llama3.1
ollama list
python Single-call.py
```

Try a statement such as “I think using LLMs in exams is fine because everyone does it.” Continue the conversation or type `exit` or `quit` to finish.

### Configuration

The script checks `OLLAMA_EXE` first, then looks for `ollama` on your PATH and finally checks the per-user Windows installation under `LOCALAPPDATA`. An invalid explicit override stops the command. Use `OLLAMA_MODEL` to select a model listed by `ollama list`. The default is `llama3.1`.

PowerShell example for a custom installation

```powershell
$env:OLLAMA_EXE = "D:\Tools\Ollama\ollama.exe"
$env:OLLAMA_MODEL = "llama3.1"
python Single-call.py
```

On macOS or Linux, a single command can select an installed model.

```bash
OLLAMA_MODEL=llama3.1 python3 Single-call.py
```

## Dialogue logs

The first completed session is saved to `parrot_dialogue_log.json` in the working directory. Later sessions use a UTC timestamp and a counter to avoid replacing an existing file. Empty sessions create no files. If you interrupt a conversation or the model fails, the program still attempts to save completed turns.

Logs contain the user input, role, model response, raw output, turn number and UTC timestamp in plain text. They are ignored by Git. Review them before sharing research examples.

## Offline tests

```bash
python -m unittest -v
```

The tests use simulated model replies and need no running Ollama service.

## Research scope

This teaching and research prototype illustrates role-based prompts for dialogue. It does not evaluate model performance or establish improvements in reasoning.

## License

[MIT](LICENSE) · Saeid Khalilian
