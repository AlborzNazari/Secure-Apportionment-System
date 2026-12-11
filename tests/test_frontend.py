"""The local page inserts names with innerHTML, so those sinks must escape."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static" / "js" / "main.js").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _function(name: str) -> str:
    match = re.search(rf"function {name}\(.*\) \{{[\s\S]*?\n\}}", JS)
    assert match, name
    return match.group(0)


def test_untrusted_text_goes_through_escape_html():
    assert "function escapeHtml(" in JS
    assert "${escapeHtml(party)}" in JS
    assert "${escapeHtml(h)}" in JS
    assert "${escapeHtml(c)}" in JS
    assert "${escapeHtml(file.name)}" in JS
    assert "csvCell(party)" in JS


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_escape_html_and_csv_cell():
    script = _function("escapeHtml") + "\n" + _function("csvCell") + """
const cases = [
  ['<img src=x onerror="alert(1)">', escapeHtml('<img src=x onerror="alert(1)">')],
  ['a&b', escapeHtml('a&b')],
  ['=cmd|calc', csvCell('=cmd|calc')],
  ['A, B', csvCell('A, B')],
  ['say "hi"', csvCell('say "hi"')],
];
console.log(JSON.stringify(cases));
"""
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True)
    img, amp, formula, comma, quoted = json.loads(out.stdout)
    assert img[1] == '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;'
    assert amp[1] == "a&amp;b"
    assert formula[1].startswith("'=")
    assert comma[1] == '"A, B"'
    assert quoted[1] == '"say ""hi"""'
