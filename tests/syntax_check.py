#!/usr/bin/env python3
"""index.html 내부 스크립트와 rules.js, sw.js의 문법 검사(함수로 감싸 컴파일만, 실행 없음)."""
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / "index.html").read_text(encoding="utf-8")
blocks = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
files = {"index.html <script> #%d" % (i + 1): b for i, b in enumerate(blocks)}
files["rules.js"] = (ROOT / "rules.js").read_text(encoding="utf-8")
files["sw.js"] = (ROOT / "sw.js").read_text(encoding="utf-8")

ctx = quickjs.Context()
failed = 0
for name, src in files.items():
    try:
        ctx.eval("(function(){\n" + src + "\n})")
        print(f"OK   {name} ({len(src)} bytes)")
    except Exception as e:  # noqa: BLE001
        failed += 1
        print(f"FAIL {name}: {e}")
sys.exit(1 if failed else 0)
