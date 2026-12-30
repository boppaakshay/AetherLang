# AetherDesk - desktop AI assistant shell powered by AetherLang.
# Standard library only; intended for Python 3.8 on Windows 7.
from __future__ import print_function
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from aetherlang import AetherEngine, AetherLangError, VERSION, gemini_request, HELP_TEXT

APP_TITLE = "AetherDesk"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"


def read_settings():
    import json
    try:
        with open(str(SETTINGS_FILE), "r", encoding="utf-8") as handle:
            value = json.load(handle)
            if isinstance(value, dict):
                return value
    except (IOError, ValueError):
        pass
    return {"model": "gemini-3-flash"}


def write_settings(settings):
    import json
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp = Path(str(SETTINGS_FILE) + ".tmp")
    with open(str(temp), "w", encoding="utf-8") as handle:
        json.dump(settings, handle, indent=2)
    os.replace(str(temp), str(SETTINGS_FILE))


class AetherDeskApp(object):
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE + " | AetherLang " + VERSION)
        self.root.geometry("980x680")
        self.root.minsize(780, 560)
        self.root.configure(bg="#101722")
        self.settings = read_settings()
        self.api_key = os.environ.get("GEMINI_API_KEY", "")
        self.model_var = tk.StringVar(value=self.settings.get("model", "gemini-3-flash"))
        self.status_var = tk.StringVar(value="Ready · Local features available")
        self.result_queue = queue.Queue()
        self._build_ui()
        self._poll_queue()
        self._log("AetherDesk started. AetherLang %s is ready." % VERSION)
        self._log("Local memory and task queue are stored in the data folder.")
        self._log("AI, app launching and website opening ask for permission when first used.")

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook", background="#101722", borderwidth=0)
        style.configure("TNotebook.Tab", background="#202c3b", foreground="#e6edf5", padding=(14, 8))
        style.map("TNotebook.Tab", background=[("selected", "#31557a")], foreground=[("selected", "#ffffff")])
        style.configure("TButton", padding=7)
        style.configure("TLabel", background="#172231", foreground="#e8eef6")
        style.configure("Header.TLabel", background="#101722", foreground="#f4f7fb", font=("Segoe UI", 18, "bold"))
        style.configure("Muted.TLabel", background="#101722", foreground="#9eb0c4", font=("Segoe UI", 9))

        header = tk.Frame(self.root, bg="#101722", padx=18, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="AETHERDESK", bg="#101722", fg="#f5f8fc", font=("Segoe UI", 19, "bold")).pack(side="left")
        tk.Label(header, text="  PERSONAL AI WORKSPACE", bg="#101722", fg="#79bfff", font=("Segoe UI", 9, "bold")).pack(side="left", pady=(8, 0))
        tk.Label(header, text="AetherLang " + VERSION, bg="#101722", fg="#9eb0c4", font=("Segoe UI", 9)).pack(side="right", pady=(8, 0))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.dashboard = tk.Frame(self.notebook, bg="#172231", padx=18, pady=18)
        self.chat = tk.Frame(self.notebook, bg="#172231", padx=14, pady=14)
        self.editor = tk.Frame(self.notebook, bg="#172231", padx=14, pady=14)
        self.memory_tab = tk.Frame(self.notebook, bg="#172231", padx=14, pady=14)
        self.settings_tab = tk.Frame(self.notebook, bg="#172231", padx=14, pady=14)
        self.notebook.add(self.dashboard, text="Dashboard")
        self.notebook.add(self.chat, text="AI Chat")
        self.notebook.add(self.editor, text="AetherLang Editor")
        self.notebook.add(self.memory_tab, text="Memory & Tasks")
        self.notebook.add(self.settings_tab, text="Settings")
        self._build_dashboard()
        self._build_chat()
        self._build_editor()
        self._build_memory()
        self._build_settings()

        footer = tk.Frame(self.root, bg="#0c121b", padx=14, pady=7)
        footer.pack(fill="x", side="bottom")
        tk.Label(footer, textvariable=self.status_var, bg="#0c121b", fg="#a9bed2", font=("Segoe UI", 9)).pack(side="left")
        tk.Label(footer, text="Windows 7 legacy build · Local-first", bg="#0c121b", fg="#70849a", font=("Segoe UI", 8)).pack(side="right")

    def _build_dashboard(self):
        tk.Label(self.dashboard, text="Your desktop assistant", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(self.dashboard, text="Run local commands, save notes, manage tasks, and connect Gemini when configured.", bg="#172231", fg="#a7b8ca", font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 18))
        cards = tk.Frame(self.dashboard, bg="#172231")
        cards.pack(fill="x")
        self._card(cards, "LANGUAGE", "AetherLang 0.2", "Custom .ael command language", 0)
        self._card(cards, "MEMORY", "Local JSON", "Stored on this computer", 1)
        self._card(cards, "AI ENGINE", "Gemini optional", "Needs your API key + internet", 2)
        launch = tk.LabelFrame(self.dashboard, text="Quick actions", bg="#172231", fg="#dce7f2", padx=12, pady=12)
        launch.pack(fill="x", pady=18)
        for name, alias in (("Notepad", "notepad"), ("Calculator", "calculator"), ("Paint", "paint"), ("Explorer", "explorer"), ("WordPad", "wordpad")):
            ttk.Button(launch, text=name, command=lambda a=alias: self._launch_app(a)).pack(side="left", padx=5, pady=4)
        info = tk.LabelFrame(self.dashboard, text="Current capabilities", bg="#172231", fg="#dce7f2", padx=12, pady=10)
        info.pack(fill="both", expand=True)
        text = ("AVAILABLE NOW\n  • AetherLang script editor and interpreter\n  • Gemini chat (API key required)\n  • Persistent local memory and task queue\n  • Permission-gated app and website launching\n\nNOT INCLUDED IN THIS BUILD\n  • Always-on microphone / wake word\n  • Automatic screen capture / OCR\n  • Full mouse and keyboard automation\n  • Floating always-on-top mini-window")
        tk.Label(info, text=text, justify="left", bg="#172231", fg="#c2d0de", font=("Consolas", 10)).pack(anchor="w")

    def _card(self, parent, label, value, detail, column):
        box = tk.Frame(parent, bg="#223247", padx=12, pady=11, highlightthickness=1, highlightbackground="#334a63")
        box.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
        parent.grid_columnconfigure(column, weight=1)
        tk.Label(box, text=label, bg="#223247", fg="#86bdf0", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(box, text=value, bg="#223247", fg="#ffffff", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=3)
        tk.Label(box, text=detail, bg="#223247", fg="#a9bbce", font=("Segoe UI", 8)).pack(anchor="w")

    def _build_chat(self):
        tk.Label(self.chat, text="AI conversation", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(self.chat, text="Your prompt is sent to Gemini only after you approve network access.", bg="#172231", fg="#9fb2c7").pack(anchor="w", pady=(3, 10))
        self.chat_log = tk.Text(self.chat, height=22, bg="#0f1824", fg="#dbe7f3", insertbackground="white", relief="flat", wrap="word", font=("Segoe UI", 10), padx=10, pady=10)
        self.chat_log.pack(fill="both", expand=True)
        row = tk.Frame(self.chat, bg="#172231")
        row.pack(fill="x", pady=(10, 0))
        self.chat_input = tk.Entry(row, bg="#25364a", fg="#ffffff", insertbackground="white", relief="flat", font=("Segoe UI", 10))
        self.chat_input.pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 8))
        self.chat_input.bind("<Return>", lambda event: self._send_chat())
        ttk.Button(row, text="Send", command=self._send_chat).pack(side="right")
        self._chat_write("AetherDesk", "Hello. Add your Gemini API key in Settings to start an AI conversation. Local AetherLang tools work without an API key.")

    def _build_editor(self):
        top = tk.Frame(self.editor, bg="#172231")
        top.pack(fill="x")
        tk.Label(top, text="AetherLang script", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Button(top, text="Open .ael", command=self._open_script).pack(side="right", padx=4)
        ttk.Button(top, text="Save .ael", command=self._save_script).pack(side="right", padx=4)
        self.script_editor = tk.Text(self.editor, height=17, bg="#0f1824", fg="#dce7f3", insertbackground="white", relief="flat", wrap="none", font=("Consolas", 10), padx=10, pady=10)
        self.script_editor.pack(fill="both", expand=True, pady=10)
        sample = '# My first AetherLang script\nLET name "Akshay"\nSAY "Welcome to AetherDesk"\nSAY $name\nMEMORY SET "project" "AetherDesk"\nMEMORY GET "project"\nTASK ADD SAY "The task queue works"\nTASK LIST\nTASK RUN\n'
        self.script_editor.insert("1.0", sample)
        bar = tk.Frame(self.editor, bg="#172231")
        bar.pack(fill="x")
        ttk.Button(bar, text="Run script", command=self._run_script).pack(side="left")
        ttk.Button(bar, text="Insert help", command=lambda: self.script_editor.insert("insert", "\n# AetherLang command reference\n" + HELP_TEXT)).pack(side="left", padx=8)
        self.script_output = tk.Text(self.editor, height=8, bg="#0b121b", fg="#b9d8f5", relief="flat", wrap="word", font=("Consolas", 9), padx=8, pady=8)
        self.script_output.pack(fill="both", expand=False, pady=(10, 0))

    def _build_memory(self):
        tk.Label(self.memory_tab, text="Local memory and task queue", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        row = tk.Frame(self.memory_tab, bg="#172231")
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="Refresh", command=self._refresh_memory).pack(side="left")
        ttk.Button(row, text="Clear task queue", command=self._clear_tasks).pack(side="left", padx=8)
        self.memory_view = tk.Text(self.memory_tab, bg="#0f1824", fg="#dce7f3", relief="flat", wrap="word", font=("Consolas", 10), padx=10, pady=10)
        self.memory_view.pack(fill="both", expand=True)
        self._refresh_memory()

    def _build_settings(self):
        tk.Label(self.settings_tab, text="Connection settings", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(self.settings_tab, text="Gemini API key (held in memory only; not saved to disk)", bg="#172231", fg="#b8c8d9").pack(anchor="w", pady=(18, 5))
        key_row = tk.Frame(self.settings_tab, bg="#172231")
        key_row.pack(fill="x")
        self.key_entry = tk.Entry(key_row, show="*", bg="#25364a", fg="#ffffff", insertbackground="white", relief="flat")
        self.key_entry.pack(side="left", fill="x", expand=True, ipady=8)
        if self.api_key:
            self.key_entry.insert(0, self.api_key)
        ttk.Button(key_row, text="Use key", command=self._set_key).pack(side="left", padx=8)
        tk.Label(self.settings_tab, text="Model ID", bg="#172231", fg="#b8c8d9").pack(anchor="w", pady=(16, 5))
        model_row = tk.Frame(self.settings_tab, bg="#172231")
        model_row.pack(fill="x")
        tk.Entry(model_row, textvariable=self.model_var, bg="#25364a", fg="#ffffff", insertbackground="white", relief="flat").pack(side="left", fill="x", expand=True, ipady=8)
        ttk.Button(model_row, text="Save model", command=self._save_model).pack(side="left", padx=8)
        tk.Label(self.settings_tab, text="Default model: gemini-3-flash. Change this to a model ID enabled for your API key if needed.", bg="#172231", fg="#91a6bb", wraplength=700, justify="left").pack(anchor="w", pady=(5, 18))
        tk.Label(self.settings_tab, text="Privacy and permissions", bg="#172231", fg="#f3f7fb", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(self.settings_tab, text="AetherDesk asks before using Gemini network access, launching approved Windows apps, or opening websites. Your API key is not written to the settings file. Local memory is stored in data\\memory.json.", bg="#172231", fg="#b8c8d9", wraplength=720, justify="left").pack(anchor="w", pady=8)

    def _set_key(self):
        self.api_key = self.key_entry.get().strip()
        self.status_var.set("Gemini key loaded for this session" if self.api_key else "Gemini key cleared")
        messagebox.showinfo(APP_TITLE, "API key loaded into memory for this session." if self.api_key else "API key cleared.")

    def _save_model(self):
        model = self.model_var.get().strip()
        if not model:
            messagebox.showerror(APP_TITLE, "Enter a model ID.")
            return
        self.settings["model"] = model
        write_settings(self.settings)
        self.status_var.set("Model setting saved")
        messagebox.showinfo(APP_TITLE, "Model ID saved.")

    def _engine(self, output):
        return AetherEngine(DATA_DIR, output=output, permission_prompt=self._permission_prompt, ai_client=self._ai_request)

    def _permission_prompt(self, capability, description):
        event = threading.Event()
        result = [False]
        def ask():
            result[0] = messagebox.askyesno("AetherDesk permission", description + "\n\nAllow this capability and remember your choice?")
            event.set()
        self.root.after(0, ask)
        event.wait()
        return result[0]

    def _ai_request(self, prompt):
        return gemini_request(self.api_key, self.model_var.get().strip(), prompt)

    def _chat_write(self, who, message):
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", who + ":\n" + message + "\n\n")
        self.chat_log.see("end")
        self.chat_log.configure(state="disabled")

    def _send_chat(self):
        prompt = self.chat_input.get().strip()
        if not prompt:
            return
        self.chat_input.delete(0, "end")
        self._chat_write("You", prompt)
        self.status_var.set("Waiting for Gemini…")
        def worker():
            try:
                engine = self._engine(lambda message: None)
                answer = engine._ask_ai(prompt)
                self.result_queue.put(("chat_ok", answer))
            except Exception as exc:
                self.result_queue.put(("chat_error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _run_script(self):
        script = self.script_editor.get("1.0", "end-1c")
        self.script_output.delete("1.0", "end")
        self.status_var.set("Running AetherLang script…")
        def output(message):
            self.result_queue.put(("script_output", str(message)))
        def worker():
            try:
                self._engine(output).run_text(script)
                self.result_queue.put(("script_done", "Script finished."))
            except Exception as exc:
                self.result_queue.put(("script_error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _launch_app(self, alias):
        command = 'APP OPEN ' + alias
        def worker():
            try:
                self._engine(lambda message: self.result_queue.put(("log", message))).run_text(command)
                self.result_queue.put(("status", "Opened " + alias))
            except Exception as exc:
                self.result_queue.put(("status", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _open_script(self):
        filename = filedialog.askopenfilename(filetypes=[("AetherLang scripts", "*.ael"), ("Text files", "*.txt"), ("All files", "*.*")])
        if filename:
            with open(filename, "r", encoding="utf-8-sig") as handle:
                self.script_editor.delete("1.0", "end")
                self.script_editor.insert("1.0", handle.read())

    def _save_script(self):
        filename = filedialog.asksaveasfilename(defaultextension=".ael", filetypes=[("AetherLang scripts", "*.ael")])
        if filename:
            with open(filename, "w", encoding="utf-8") as handle:
                handle.write(self.script_editor.get("1.0", "end-1c"))
            self.status_var.set("Script saved")

    def _refresh_memory(self):
        engine = self._engine(lambda message: None)
        self.memory_view.delete("1.0", "end")
        self.memory_view.insert("end", "SAVED MEMORY\n============\n")
        if engine.memory:
            for key in sorted(engine.memory):
                self.memory_view.insert("end", "%s : %s\n" % (key, engine.memory[key]))
        else:
            self.memory_view.insert("end", "No saved memory yet.\n")
        self.memory_view.insert("end", "\nTASK QUEUE\n==========\n")
        if engine.tasks:
            for index, task in enumerate(engine.tasks, 1):
                self.memory_view.insert("end", "%d. %s\n" % (index, " ".join(task)))
        else:
            self.memory_view.insert("end", "Queue is empty.\n")
        self.memory_view.insert("end", "\nPERMISSIONS\n===========\n")
        for key in ("ai.network", "desktop.launch", "browser.open"):
            state = "GRANTED" if engine.permissions.get(key) else "ASK EACH FIRST USE"
            self.memory_view.insert("end", "%s : %s\n" % (key, state))

    def _clear_tasks(self):
        if not messagebox.askyesno(APP_TITLE, "Clear all queued tasks?"):
            return
        engine = self._engine(lambda message: None)
        engine.tasks = []
        engine.save_tasks()
        self._refresh_memory()
        self.status_var.set("Task queue cleared")

    def _log(self, message):
        if hasattr(self, "chat_log"):
            self._chat_write("System", message)

    def _poll_queue(self):
        try:
            while True:
                kind, value = self.result_queue.get_nowait()
                if kind == "chat_ok":
                    self._chat_write("AetherDesk AI", value)
                    self.status_var.set("AI response received")
                elif kind == "chat_error":
                    self._chat_write("AetherDesk error", value)
                    self.status_var.set("AI request failed")
                elif kind == "script_output":
                    self.script_output.insert("end", value + "\n")
                    self.script_output.see("end")
                elif kind == "script_done":
                    self.script_output.insert("end", value + "\n")
                    self.status_var.set(value)
                    self._refresh_memory()
                elif kind == "script_error":
                    self.script_output.insert("end", "ERROR: " + value + "\n")
                    self.status_var.set("Script failed")
                elif kind == "log":
                    self._log(value)
                elif kind == "status":
                    self.status_var.set(value)
                    self._refresh_memory()
        except queue.Empty:
            pass
        self.root.after(150, self._poll_queue)


def main():
    root = tk.Tk()
    AetherDeskApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
