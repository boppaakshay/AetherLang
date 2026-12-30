# AetherLang 0.2 - a small domain-specific language for AetherDesk.
# Target: Python 3.8 standard library; designed for legacy Windows compatibility.
from __future__ import print_function
import json
import os
import re
import shlex
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

VERSION = "0.2.0"
APP_ALLOWLIST = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "explorer": ["explorer.exe"],
    "wordpad": ["write.exe"],
}
CAPABILITIES = {
    "ai.network": "Send your text prompt to Gemini over HTTPS.",
    "desktop.launch": "Launch one of the built-in Windows applications.",
    "browser.open": "Open an HTTP/HTTPS address in your default browser.",
}
HELP_TEXT = """AETHERLANG 0.2 QUICK REFERENCE

SAY \"Hello\"                         Display a message
LET name \"Akshay\"                  Set a variable
SAY $name                            Display a variable
MEMORY SET \"key\" \"value\"          Save local memory
MEMORY GET \"key\"                   Read local memory
MEMORY DELETE \"key\"                Delete local memory
TASK ADD SAY \"later\"               Add a task to the queue
TASK LIST                            List queued tasks
TASK RUN                             Run queued tasks
TASK CLEAR                           Clear queued tasks
APP OPEN notepad                     Launch an allowed Windows app
URL OPEN \"https://example.com\"      Open a website
AI ASK \"Explain inertia\"            Ask Gemini (API key required)
HELP                                 Show this help

Scripts use one command per line. Lines beginning with # are comments.
No shell commands, eval, exec, arbitrary executable paths, or arbitrary code execution.
"""


class AetherLangError(Exception):
    pass


def _read_json(path, fallback):
    try:
        with open(str(path), "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (IOError, ValueError, TypeError):
        return fallback


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(str(path) + ".tmp")
    with open(str(temp), "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
    os.replace(str(temp), str(path))


def tokenize(line, line_number):
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = "#"
    try:
        return list(lexer)
    except ValueError as exc:
        raise AetherLangError("Line %d: %s" % (line_number, exc))


class AetherEngine(object):
    def __init__(self, data_dir, output=None, permission_prompt=None, ai_client=None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.memory_path = self.data_dir / "memory.json"
        self.queue_path = self.data_dir / "tasks.json"
        self.permissions_path = self.data_dir / "permissions.json"
        self.memory = _read_json(self.memory_path, {})
        self.tasks = _read_json(self.queue_path, [])
        self.permissions = _read_json(self.permissions_path, {})
        self.variables = {}
        self.output = output or (lambda message: None)
        self.permission_prompt = permission_prompt or (lambda capability, description: False)
        self.ai_client = ai_client

    def emit(self, message):
        self.output(str(message))

    def save_memory(self):
        _write_json(self.memory_path, self.memory)

    def save_tasks(self):
        _write_json(self.queue_path, self.tasks)

    def save_permissions(self):
        _write_json(self.permissions_path, self.permissions)

    def permission(self, capability):
        if self.permissions.get(capability) is True:
            return True
        approved = self.permission_prompt(capability, CAPABILITIES[capability])
        if approved:
            self.permissions[capability] = True
            self.save_permissions()
        return approved

    def _expand(self, tokens):
        result = []
        for token in tokens:
            match = re.match(r"^\$([A-Za-z_][A-Za-z0-9_]*)$", token)
            if match:
                name = match.group(1)
                if name not in self.variables:
                    raise AetherLangError("Unknown variable: %s" % name)
                result.append(str(self.variables[name]))
            else:
                result.append(token)
        return result

    def _ask_ai(self, prompt):
        if not self.permission("ai.network"):
            raise AetherLangError("AI network permission was not granted")
        if not self.ai_client:
            raise AetherLangError("Add your Gemini API key in Settings before using AI")
        answer = self.ai_client(prompt)
        self.emit("AI: " + answer)
        return answer

    def _open_app(self, alias):
        alias = alias.lower()
        if alias not in APP_ALLOWLIST:
            raise AetherLangError("App not allowed. Available: %s" % ", ".join(sorted(APP_ALLOWLIST)))
        if not self.permission("desktop.launch"):
            raise AetherLangError("Desktop launch permission was not granted")
        try:
            subprocess.Popen(APP_ALLOWLIST[alias], shell=False)
        except OSError as exc:
            raise AetherLangError("Could not launch %s: %s" % (alias, exc))
        self.emit("Opened " + alias)

    def _open_url(self, address):
        parsed = urllib.parse.urlparse(address)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise AetherLangError("Only complete HTTP or HTTPS addresses are allowed")
        if not self.permission("browser.open"):
            raise AetherLangError("Browser permission was not granted")
        webbrowser.open(address)
        self.emit("Opened website in the default browser")

    def execute_tokens(self, tokens, line_number=0, queued=False):
        if not tokens:
            return
        tokens = self._expand(tokens)
        command = tokens[0].upper()
        if command == "HELP":
            self.emit(HELP_TEXT)
        elif command == "SAY":
            if len(tokens) < 2:
                raise AetherLangError("SAY requires text")
            self.emit(" ".join(tokens[1:]))
        elif command == "LET":
            if len(tokens) < 3 or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", tokens[1]):
                raise AetherLangError("Syntax: LET variable \"value\"")
            self.variables[tokens[1]] = " ".join(tokens[2:])
            self.emit("Variable saved: " + tokens[1])
        elif command == "MEMORY":
            if len(tokens) < 3:
                raise AetherLangError("Syntax: MEMORY SET/GET/DELETE key [value]")
            operation, key = tokens[1].upper(), tokens[2]
            if operation == "SET":
                if len(tokens) < 4:
                    raise AetherLangError("MEMORY SET requires a value")
                self.memory[key] = " ".join(tokens[3:])
                self.save_memory()
                self.emit("Saved memory: " + key)
            elif operation == "GET":
                self.emit(self.memory.get(key, "No memory found: " + key))
            elif operation == "DELETE":
                self.memory.pop(key, None)
                self.save_memory()
                self.emit("Deleted memory: " + key)
            else:
                raise AetherLangError("Unknown MEMORY operation: " + operation)
        elif command == "TASK":
            if len(tokens) < 2:
                raise AetherLangError("Syntax: TASK ADD/LIST/RUN/CLEAR")
            operation = tokens[1].upper()
            if operation == "ADD":
                if queued or len(tokens) < 4:
                    raise AetherLangError("Syntax: TASK ADD SAY \"message\"")
                task = tokens[2:]
                if task[0].upper() not in ("SAY", "APP", "URL", "AI", "MEMORY"):
                    raise AetherLangError("This task type is not allowed")
                self.tasks.append(task)
                self.save_tasks()
                self.emit("Task added. Queue length: %d" % len(self.tasks))
            elif operation == "LIST":
                if not self.tasks:
                    self.emit("Task queue is empty")
                for index, task in enumerate(self.tasks, 1):
                    self.emit("%d. %s" % (index, " ".join(task)))
            elif operation == "RUN":
                pending = list(self.tasks)
                self.tasks = []
                self.save_tasks()
                for index, task in enumerate(pending, 1):
                    self.emit("[Task %d/%d]" % (index, len(pending)))
                    try:
                        self.execute_tokens(task, line_number, queued=True)
                    except AetherLangError as exc:
                        self.emit("Task failed: " + str(exc))
            elif operation == "CLEAR":
                self.tasks = []
                self.save_tasks()
                self.emit("Task queue cleared")
            else:
                raise AetherLangError("Unknown TASK operation: " + operation)
        elif command == "APP":
            if len(tokens) != 3 or tokens[1].upper() != "OPEN":
                raise AetherLangError("Syntax: APP OPEN notepad")
            self._open_app(tokens[2])
        elif command == "URL":
            if len(tokens) != 3 or tokens[1].upper() != "OPEN":
                raise AetherLangError("Syntax: URL OPEN \"https://example.com\"")
            self._open_url(tokens[2])
        elif command == "AI":
            if len(tokens) < 3 or tokens[1].upper() != "ASK":
                raise AetherLangError("Syntax: AI ASK \"your question\"")
            as_index = None
            for index in range(2, len(tokens) - 1):
                if tokens[index].upper() == "AS":
                    as_index = index
                    break
            if as_index is None:
                prompt, target = " ".join(tokens[2:]), None
            else:
                prompt, target = " ".join(tokens[2:as_index]), tokens[as_index + 1]
                if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", target):
                    raise AetherLangError("Invalid variable name after AS")
            answer = self._ask_ai(prompt)
            if target:
                self.variables[target] = answer
        else:
            raise AetherLangError("Unknown command: %s. Type HELP." % tokens[0])

    def run_text(self, text):
        for line_number, line in enumerate(text.splitlines(), 1):
            tokens = tokenize(line, line_number)
            if not tokens:
                continue
            try:
                self.execute_tokens(tokens, line_number)
            except AetherLangError as exc:
                raise AetherLangError("%s (line %d)" % (exc, line_number))

    def run_file(self, filename):
        with open(str(filename), "r", encoding="utf-8-sig") as handle:
            self.run_text(handle.read())


def gemini_request(api_key, model, prompt, timeout=35):
    if not api_key:
        raise AetherLangError("Gemini API key is missing")
    if not re.match(r"^[A-Za-z0-9._-]+$", model):
        raise AetherLangError("Invalid Gemini model name")
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % urllib.parse.quote(model, safe="")
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4, "maxOutputTokens": 900}}
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={
        "Content-Type": "application/json", "x-goog-api-key": api_key,
        "User-Agent": "AetherDesk-AetherLang/0.2"
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:600]
        except Exception:
            pass
        raise AetherLangError("Gemini HTTP %s: %s" % (exc.code, detail))
    except (urllib.error.URLError, IOError, ValueError) as exc:
        raise AetherLangError("AI connection failed: %s" % exc)
    try:
        answer = "\n".join(part.get("text", "") for part in result["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError, TypeError):
        raise AetherLangError("Unexpected response from Gemini")
    if not answer:
        raise AetherLangError("Gemini returned an empty answer")
    return answer
