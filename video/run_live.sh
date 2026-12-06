#!/bin/bash
# Runs inside the recorded terminal. The key is fetched silently and never printed.
cd "$(dirname "$0")/.."
export ANTHROPIC_API_KEY="$(secret-get glasshouse-api glasshouse 2>/dev/null)"
export SPECLOCK_WORKSPACE_ID=wrkspc_01Mt8CRAhENgX71a2s53fUii SPECLOCK_USD_CAP=6
rm -f video/run/usage-calls.jsonl; export SPECLOCK_USAGE_LOG=$PWD/video/run/usage-calls.jsonl
clear
printf '\033[38;2;205;209;117m$\033[0m ls examples/docs\n'; ls examples/docs
printf '\n\033[38;2;205;209;117m$\033[0m python film_client.py spec.pdf submittal.pdf bid-1.pdf bid-2.pdf bid-3.pdf\n'
D=examples/docs
.venv/bin/python -u video/film_client.py $D/r12-s08-spec.pdf $D/r12-s08-submittal.pdf $D/example-power.pdf $D/placeholder-energy.pdf $D/sample-ups.pdf 2>&1 | tee video/run/session-raw.txt | grep --line-buffered -v -E "^(Processing request|HTTP Request)"
echo; echo "[run finished]"; sleep 600
