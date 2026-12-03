#!/bin/bash
# Builds dist/watch-skill.zip: the kit people download. No proof, no git, no .env, no caches.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf dist
mkdir -p dist/stage/watch-skill
tar --exclude=.git --exclude=proof --exclude=review --exclude=dist --exclude=build.sh --exclude=.DS_Store \
    --exclude=__pycache__ --exclude='*.pyc' --exclude=.env --exclude='*.env' \
    -cf - . | tar -xf - -C dist/stage/watch-skill
# .gitignore files ship on purpose (root and watch/) so a user's .env is never committed. The example env file ships too (no key in it)
cp watch/.env.example dist/stage/watch-skill/watch/.env.example
(cd dist/stage && zip -qr ../watch-skill.zip watch-skill)
rm -rf dist/stage
unzip -l dist/watch-skill.zip
