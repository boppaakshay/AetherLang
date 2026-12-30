# Standard-library regression tests for AetherLang 0.2.
# Run from the repository root: python -m unittest discover -s tests -v
from __future__ import print_function

import tempfile
import unittest

from aetherlang import AetherEngine, AetherLangError


class AetherLangTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.messages = []
        self.permissions_requested = []

        def ask_permission(capability, description):
            self.permissions_requested.append(capability)
            return False

        self.engine = AetherEngine(
            self.temp_dir.name,
            output=self.messages.append,
            permission_prompt=ask_permission,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_script(self, source):
        self.engine.run_text(source)

    def test_say_and_variables(self):
        self.run_script('LET learner "Aether Student"\nSAY $learner')
        self.assertIn("Aether Student", self.messages)

    def test_quoted_text_is_kept_together(self):
        self.run_script('SAY "hello from AetherLang"')
        self.assertEqual(self.messages[-1], "hello from AetherLang")

    def test_memory_persists_between_engine_instances(self):
        self.run_script('MEMORY SET "subject" "engineering mechanics"')
        second = AetherEngine(self.temp_dir.name, output=self.messages.append)
        second.run_text('MEMORY GET "subject"')
        self.assertEqual(self.messages[-1], "engineering mechanics")

    def test_memory_delete(self):
        self.run_script('MEMORY SET "temporary" "value"\nMEMORY DELETE "temporary"\nMEMORY GET "temporary"')
        self.assertEqual(self.messages[-1], "No memory found: temporary")

    def test_task_queue_add_list_and_run(self):
        self.run_script('TASK ADD SAY "queued message"\nTASK LIST\nTASK RUN')
        self.assertIn("queued message", self.messages)
        self.assertEqual(self.engine.tasks, [])

    def test_task_queue_persists_between_engine_instances(self):
        self.run_script('TASK ADD SAY "saved task"')
        second = AetherEngine(self.temp_dir.name, output=self.messages.append)
        second.run_text("TASK LIST")
        self.assertTrue(any("saved task" in message for message in self.messages))

    def test_unknown_variable_has_line_number(self):
        with self.assertRaises(AetherLangError) as caught:
            self.run_script("SAY $missing")
        self.assertIn("line 1", str(caught.exception))
        self.assertIn("Unknown variable", str(caught.exception))

    def test_unknown_command_is_rejected(self):
        with self.assertRaises(AetherLangError):
            self.run_script("RUN arbitrary command")

    def test_shell_and_python_execution_commands_are_not_supported(self):
        for command in ("SHELL whoami", "EXEC print(1)", "EVAL 1+1"):
            with self.subTest(command=command):
                with self.assertRaises(AetherLangError):
                    self.run_script(command)

    def test_app_launch_requires_permission(self):
        with self.assertRaises(AetherLangError):
            self.run_script("APP OPEN notepad")
        self.assertEqual(self.permissions_requested, ["desktop.launch"])

    def test_unlisted_app_is_rejected_before_permission(self):
        with self.assertRaises(AetherLangError):
            self.run_script("APP OPEN powershell")
        self.assertEqual(self.permissions_requested, [])

    def test_only_http_and_https_urls_are_accepted(self):
        with self.assertRaises(AetherLangError):
            self.run_script('URL OPEN "file:///C:/Windows/win.ini"')
        self.assertEqual(self.permissions_requested, [])

    def test_valid_url_still_requires_permission(self):
        with self.assertRaises(AetherLangError):
            self.run_script('URL OPEN "https://example.com"')
        self.assertEqual(self.permissions_requested, ["browser.open"])

    def test_ai_command_uses_injected_client_and_can_set_variable(self):
        engine = AetherEngine(
            self.temp_dir.name,
            output=self.messages.append,
            permission_prompt=lambda capability, description: True,
            ai_client=lambda prompt: "Answer for: " + prompt,
        )
        engine.run_text('AI ASK "What is inertia?" AS reply\nSAY $reply')
        self.assertEqual(self.messages[-1], "Answer for: What is inertia?")

    def test_ai_command_without_client_fails_clearly(self):
        engine = AetherEngine(
            self.temp_dir.name,
            output=self.messages.append,
            permission_prompt=lambda capability, description: True,
        )
        with self.assertRaises(AetherLangError) as caught:
            engine.run_text('AI ASK "hello"')
        self.assertIn("Gemini API key", str(caught.exception))

    def test_permission_is_remembered_after_approval(self):
        engine = AetherEngine(
            self.temp_dir.name,
            output=self.messages.append,
            permission_prompt=lambda capability, description: True,
        )
        self.assertTrue(engine.permission("browser.open"))
        second = AetherEngine(
            self.temp_dir.name,
            output=self.messages.append,
            permission_prompt=lambda capability, description: self.fail("Should reuse saved permission"),
        )
        self.assertTrue(second.permission("browser.open"))


if __name__ == "__main__":
    unittest.main()
