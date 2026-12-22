"""One-off helper: adds the sa-tenders MCP server to Claude Desktop's config.

Run once with:  python connect_claude.py
It keeps everything already in the config and saves a backup first.
"""

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent.resolve()
appdata = Path(os.environ["APPDATA"])
localappdata = Path(os.environ.get("LOCALAPPDATA", ""))

# Normal install, and the Microsoft Store install (which keeps its files elsewhere)
candidates = [appdata / "Claude" / "claude_desktop_config.json"]
packages = localappdata / "Packages"
if packages.exists():
    for pkg in packages.glob("Claude_*"):
        candidates.append(pkg / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json")

targets = [p for p in candidates if p.parent.exists()] or [candidates[0]]

for config_path in targets:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config = {}
    if config_path.exists() and config_path.read_text(encoding="utf-8").strip():
        shutil.copy(config_path, config_path.with_suffix(".json.bak"))
        config = json.loads(config_path.read_text(encoding="utf-8"))

    config.setdefault("mcpServers", {})["sa-tenders"] = {
        "command": str(Path(sys.executable)),
        "args": [str(HERE / "server.py")],
    }
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"Updated: {config_path}")

print("Done. Now fully quit Claude Desktop (system tray -> Quit) and open it again.")
