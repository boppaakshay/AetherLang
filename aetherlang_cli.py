# AetherLang command-line runner; Python 3.8 standard library only.
from __future__ import print_function
import argparse
import os
import sys
from pathlib import Path
from aetherlang import AetherEngine, AetherLangError, gemini_request, HELP_TEXT

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def prompt_permission(capability, description):
    print("\nPermission requested: %s" % capability)
    print(description)
    answer = input("Allow and remember? [y/N]: ").strip().lower()
    return answer in ("y", "yes")


def main():
    parser = argparse.ArgumentParser(description="AetherLang custom AI-assistant language")
    sub = parser.add_subparsers(dest="mode")
    run_parser = sub.add_parser("run", help="Run a .ael program")
    run_parser.add_argument("file")
    sub.add_parser("help", help="Show language commands")
    args = parser.parse_args()
    if args.mode == "help" or not args.mode:
        print(HELP_TEXT)
        return 0
    key = os.environ.get("GEMINI_API_KEY", "")
    def ai_client(prompt):
        model = os.environ.get("GEMINI_MODEL", "gemini-3-flash")
        return gemini_request(key, model, prompt)
    engine = AetherEngine(DATA_DIR, output=print, permission_prompt=prompt_permission, ai_client=ai_client)
    try:
        path = Path(args.file)
        if not path.is_absolute():
            path = BASE_DIR / path
        engine.run_file(path)
    except (AetherLangError, IOError) as exc:
        print("AetherLang error: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
