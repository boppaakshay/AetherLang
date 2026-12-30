AETHERDESK + AETHERLANG 0.2 - WINDOWS 7 PACKAGE
================================================

FAST START
----------
1. Extract this entire folder to C:\AetherDesk.
2. Double-click Run-AetherDesk.bat.
3. If Windows says Python is missing, install Python 3.8 64-bit with Tcl/Tk selected.
4. The desktop app opens. Use Dashboard, AI Chat, AetherLang Editor, Memory & Tasks, and Settings.

NO PYTHON SETUP COMMANDS ARE NEEDED AFTER PYTHON IS INSTALLED.

WHAT THIS PACKAGE INCLUDES
--------------------------
- AetherDesk desktop GUI built with Tkinter.
- AetherLang 0.2 custom command language and interpreter.
- Local persistent memory and task queue.
- Gemini chat and AI ASK command (API key + internet required).
- Permission prompts for network, application launching, and websites.
- Restricted Windows application launcher: Notepad, Calculator, Paint, Explorer, WordPad.
- Script editor for .ael programs.

HOW TO RUN A SCRIPT
-------------------
1. Open the AetherLang Editor tab.
2. Edit the sample or open an existing .ael file.
3. Click Run script.

Example:
LET name "Akshay"
SAY "Hello from my AI assistant"
SAY $name
MEMORY SET "project" "AetherDesk"
MEMORY GET "project"
TASK ADD SAY "Task finished"
TASK RUN

AI SETUP
--------
1. Create/get a Gemini API key from Google's AI Studio.
2. Open Settings inside AetherDesk.
3. Paste the key and click Use key.
4. Confirm the network permission when prompted.
5. Open AI Chat and send a question, or run examples\ask_ai.ael.
The API key is held in memory for that app session; it is not saved in the settings file.
The default model is gemini-3-flash. If that model is unavailable for your API key, edit the model ID in Settings.

WINDOWS 7 NOTES
---------------
- Designed for 64-bit Windows 7 with Python 3.8 and Tkinter.
- Python 3.8 is end-of-life. Windows 7 itself is unsupported. Use this legacy setup carefully.
- This package is source code, not a compiled EXE.
- No microphone capture/wake word, Vosk integration, OCR/screen capture, full mouse/keyboard control,
  or floating overlay is included in this first desktop build. The UI states these limitations explicitly.
- AI requires internet, a working TLS connection, an API key, and a currently available model ID.
- Do not use untrusted AetherLang scripts. The interpreter intentionally has no shell/eval/exec commands.

TROUBLESHOOTING
---------------
If the app does not open, double-click Check-System.bat and share the exact output.
If Python is not recognized, install Python 3.8 x64 and enable Add Python to PATH.
If Tkinter import fails, rerun the Python installer and add Tcl/Tk and IDLE.
If Gemini errors, confirm the API key/model and internet/TLS access.

PROJECT FILES
-------------
aetherdesk.py          Desktop application
 aetherlang.py         AetherLang interpreter
Run-AetherDesk.bat     Double-click desktop launcher
Run-AetherLang.bat     Run a .ael script from command line
Check-System.bat       Python/Tkinter diagnostic
examples\              Sample .ael scripts
data\                  Local memory, tasks, permissions, settings
