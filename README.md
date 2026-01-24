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

## Requirements

- Python **3.10+** (tested with Python 3.14)
- Ollama (local LLM runtime)

### Install Ollama
Download and install from:
https://ollama.com/download


After installation, pull a model (e.g.):
```bash
ollama pull llama3.1

---

#Configuration (Windows)

The script assumes Ollama is installed at:
C:\Users\<your-username>\AppData\Local\Programs\Ollama\ollama.exe

If your path differs, update this line in the script:
OLLAMA_EXE = r"C:\Path\To\Ollama\ollama.exe"

Ensure the model name matches the output of:
ollama list


Running the Prototype

From the project directory:

python Single-call.py

You should see:

Reasonable Parrots (Option A, Ollama). Type 'exit' to quit.

Type a statement or question to begin the dialogue.

---

#Example input
I think using LLMs in exams is fine because everyone does it.
Example output
Aristotelian: That reasoning seems to rely on an appeal to popularity. 
What reasons do you have that directly support the claim that this practice is acceptable?

Type your response to continue the dialogue.


Output and Logging

All dialogue turns are stored in:

parrot_dialogue_log.json

Each turn includes:

turn index

user input

active parrot role

model response

raw model output

UTC timestamp

This log is intended for:

extracting illustrative dialogue excerpts,

qualitative analysis,

inclusion as examples in an academic paper.

Design Scope and Limitations

This prototype:

does not evaluate model performance,

does not compare models,

does not claim improved reasoning or correctness.

Instead, it serves as a proof-of-concept demonstrating how prompt-based role conditioning can structure human–LLM dialogue in line with principles from argumentation theory.

Intended Use

Research prototyping

Illustrative examples for academic papers

Exploring alternative interaction designs for LLMs

Teaching and discussion of argumentation-aware AI systems

License

This project is provided for academic and research purposes.



---


If you want, next I can:
- adapt this README to a **conference submission style**,
- add a short **“Method” subsection** aligned with your paper,
- or help you write a **reproducibility note**.


Just tell me 👍

Saeid Khalilian
