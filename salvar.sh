#!/bin/sh
# commit + push com nova tentativa se outro robô gravou antes
set -e
git config user.name "radar-robo"; git config user.email "radar-robo@users.noreply.github.com"
for p in "$@"; do [ -e "$p" ] && git add -A "$p"; done
git diff --cached --quiet && { echo "nada mudou"; exit 0; }
git commit -q -m "$ROBO $(date -u +%Y-%m-%dT%H:%MZ)"
for i in 1 2 3 4 5; do git pull -q --rebase && git push -q && exit 0; sleep $((i*3)); done
exit 1
