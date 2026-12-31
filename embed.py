"""Refresh the static page's offline copy of the release delta."""
from base64 import b64encode
from pathlib import Path
root = Path(__file__).resolve().parent
data = b64encode((root / 'v300.patch').read_bytes()).decode()
(root / 'docs/patch.js').write_text(f"const patch64 = '{data}';\n", encoding='ascii')
