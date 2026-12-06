#!/usr/bin/env bash
# Download the public source PDFs listed in data/manifest.yaml into data/downloads/.
# Files are never committed (data/downloads/ is git-ignored). Re-runs skip files already present.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/downloads"; mkdir -p "$out"
PY="${PYTHON:-python3}"
"$PY" - "$here/manifest.yaml" <<'PYEOF' | while IFS=$'\t' read -r id url sha; do
import sys, yaml
for d in yaml.safe_load(open(sys.argv[1]))["documents"]:
    print(f'{d["id"]}\t{d["url"]}\t{d.get("sha256","")}')
PYEOF
  f="$out/$id.pdf"
  if [ ! -s "$f" ]; then
    echo "fetch $id"
    curl -fsSL --retry 2 -A "Mozilla/5.0 (speclock data fetch)" -o "$f.part" "$url" || { echo "FAIL $id ($url)"; rm -f "$f.part"; continue; }
    mv "$f.part" "$f"
  fi
  head -c 5 "$f" | grep -q '%PDF-' || { echo "FAIL $id: not a PDF"; continue; }
  got="$(shasum -a 256 "$f" | cut -c1-64)"
  if [ -n "$sha" ] && [ "$got" != "$sha" ]; then echo "WARN $id: sha256 differs from manifest (publisher update?)"; else echo "ok   $id"; fi
done
