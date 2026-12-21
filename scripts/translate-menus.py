#!/usr/bin/env python3
"""Wrap only generic display labels in the pinned menu source; leave game data intact."""
import json
import re
import sys
from pathlib import Path

menu, catalog = map(Path, sys.argv[1:])
text = menu.read_text()
labels = {json.loads(m.group(1)) for m in re.finditer(r'^\s*\{("(?:\\.|[^"\\])*"),\s*"(?:\\.|[^"\\])*"\},$', catalog.read_text(), re.M)}
if not labels:
    raise SystemExit("Missing menu translation catalog")
anchor = "void menus(void)"
if text.count(anchor) != 1:
    raise SystemExit("Expected menu entry point was not found")
head, body = text.split(anchor)
count = 0
def translate(match):
    global count
    if json.loads(match.group(0)) not in labels:
        return match.group(0)
    count += 1
    return "webos_tr(" + match.group(0) + ")"
lines = []
for line in body.splitlines(keepends=True):
    if re.search(r'\b(?:menutext|gametext|gametextpal)\s*\(', line) and not line.lstrip().startswith("//"):
        line = re.sub(r'"(?:\\.|[^"\\])*"', translate, line)
        line = line.replace("gametextpal(c,yy, opts[ii],", "gametextpal(c,yy, webos_tr(opts[ii]),")
        line = line.replace("gametextpal(d,yy, s[ud.weaponswitch],", "gametextpal(d,yy, webos_tr(s[ud.weaponswitch]),")
    lines.append(line)
if count < 100:
    raise SystemExit(f"Unexpected number of translated menu labels: {count}")
menu.write_text(head + "extern const char *webos_tr(const char *);\n\n" + anchor + "".join(lines))
print(f"Wrapped {count} menu label occurrences")
