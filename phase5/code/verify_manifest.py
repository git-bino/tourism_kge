"""Verify file hashes without importing RDF dependencies."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
expected=json.loads((root/'manifest.json').read_text())['sha256']
errors=[p for p,h in expected.items() if not (root/p).is_file() or hashlib.sha256((root/p).read_bytes()).hexdigest()!=h]
print(f'{len(expected)-len(errors)}/{len(expected)} listed files match' + ('; '+str(errors) if errors else ''))
sys.exit(bool(errors))
