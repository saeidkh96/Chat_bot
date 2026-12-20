"""Offline regression tests for the Reasonable Parrots command line."""

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "parrots", Path(__file__).with_name("Single-call.py")
)
parrots = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = parrots
spec.loader.exec_module(parrots)


class DialogueTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temporary.name)
        env = patch.dict(
            os.environ, {"OLLAMA_EXE": "", "OLLAMA_MODEL": "", "LOCALAPPDATA": ""}
        )
        env.start()
        self.addCleanup(env.stop)

    def cli(self, inputs):
        with (
            patch("builtins.input", side_effect=inputs),
            patch("sys.stdout", io.StringIO()),
            patch("sys.stderr", io.StringIO()) as errors,
        ):
            result = parrots.run_cli()
            return result, errors.getvalue()

    def test_explicit_executable_and_model_with_unicode_input(self):
        os.environ.update(OLLAMA_EXE="/custom path/ollama", OLLAMA_MODEL="local:test")
        with (
            patch("shutil.which", return_value="/custom path/ollama") as which,
            patch(
                "subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="hello"),
            ) as run,
        ):
            self.assertEqual(
                parrots.llm_chat([{"role": "user", "content": "سلام"}]), "hello"
            )
        which.assert_called_once_with("/custom path/ollama")
        self.assertEqual(
            run.call_args.args[0], ["/custom path/ollama", "run", "local:test"]
        )
        self.assertIn("سلام", run.call_args.kwargs["input"])
        self.assertEqual(run.call_args.kwargs["encoding"], "utf-8")

    def test_uses_path_by_default(self):
        with patch("shutil.which", return_value="/bin/ollama") as which:
            self.assertEqual(parrots.resolve_ollama(), "/bin/ollama")
        which.assert_called_once_with("ollama")

    def test_windows_per_user_install(self):
        binary = Path("Local Data/Programs/Ollama/ollama.exe")
        binary.parent.mkdir(parents=True)
        binary.touch()
        os.environ["LOCALAPPDATA"] = str(Path("Local Data").resolve())
        with patch("shutil.which", return_value=None):
            self.assertEqual(Path(parrots.resolve_ollama()), binary.resolve())

    def test_bad_override_does_not_fall_back_to_another_runner(self):
        os.environ["OLLAMA_EXE"] = "missing"
        with patch("shutil.which", return_value=None) as which:
            status, error = self.cli(["test"])
        self.assertEqual(status, 1)
        self.assertIn("OLLAMA_EXE", error)
        which.assert_called_once_with("missing")
        self.assertFalse(list(Path.cwd().glob("*.json")))

    def test_missing_ollama_explains_configuration(self):
        with patch("shutil.which", return_value=None):
            status, error = self.cli(["test"])
        self.assertEqual(status, 1)
        self.assertIn("Install Ollama", error)

    def test_empty_model_reply_does_not_commit_a_turn(self):
        state = parrots.DialogueState()
        with (
            patch.object(parrots, "resolve_ollama", return_value="ollama"),
            patch(
                "subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, stdout="  "),
            ),
            self.assertRaises(ValueError),
        ):
            parrots.parrot_turn(state, "first")
        self.assertEqual(state, parrots.DialogueState())

    def test_old_log_and_successful_turn_survive_a_later_failure(self):
        previous = Path("parrot_dialogue_log.json")
        previous.write_text("original", encoding="utf-8")
        answers = [
            "PARROT: Socratic\nTEXT: چرا؟",
            subprocess.CalledProcessError(2, ["ollama"]),
        ]
        with patch.object(parrots, "llm_chat", side_effect=answers):
            status, error = self.cli(["   ", "نظر من", "second"])
        self.assertEqual(status, 1)
        self.assertIn("ollama list", error)
        self.assertEqual(previous.read_text(encoding="utf-8"), "original")
        (saved,) = Path.cwd().glob("parrot_dialogue_log_*.json")
        turns = json.loads(saved.read_text(encoding="utf-8"))
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]["user"], "نظر من")
        self.assertEqual(turns[0]["text"], "چرا؟")

    def test_empty_session_writes_nothing(self):
        for stop in ["exit", "QUIT", EOFError(), KeyboardInterrupt()]:
            with self.subTest(stop=stop):
                self.assertEqual(self.cli([" ", stop]), (0, ""))
                self.assertFalse(list(Path.cwd().glob("*.json")))

    def test_interrupted_session_keeps_completed_turns(self):
        with patch.object(
            parrots, "llm_chat", return_value="PARROT: Eclectic\nTEXT: Why?"
        ):
            self.assertEqual(self.cli(["one", KeyboardInterrupt()]), (0, ""))
        path = Path("parrot_dialogue_log.json")
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8"))[0]["parrot"], "Eclectic"
        )

    def test_log_write_failure_is_reported(self):
        with (
            patch.object(parrots, "llm_chat", return_value="Why?"),
            patch.object(
                parrots, "save_dialogue", side_effect=PermissionError("read-only")
            ),
        ):
            status, error = self.cli(["one", "quit"])
        self.assertEqual(status, 1)
        self.assertIn("Could not save", error)


if __name__ == "__main__":
    unittest.main()
