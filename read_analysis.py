import pathlib
import sys
sys.stdout.reconfigure(encoding='utf-8')
p = list(pathlib.Path(r"D:/story-to-script-agent/outputs").rglob("analysis.md"))
if p:
    print(p[-1].read_text(encoding="utf-8")[:8000])
else:
    print("File not found")
