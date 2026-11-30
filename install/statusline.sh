#!/bin/sh
# Installs the two-line Claude Code status bar into ~/.claude.
# Usage: sh install/statusline.sh   or   curl -fsSL <raw-url>/install/statusline.sh | sh
set -e
BASE=${SKILLS_BASE:-https://raw.githubusercontent.com/ChmielewskiPatryk/skills/main}
ASSET=plugins/claude-setup/skills/install-common-things/assets/statusline-command.sh
DIR="$HOME/.claude"; DST="$DIR/statusline-command.sh"; SET="$DIR/settings.json"

command -v jq >/dev/null || { echo "jq is required (apt-get install jq / brew install jq)" >&2; exit 1; }
mkdir -p "$DIR"; [ -f "$SET" ] || echo '{}' > "$SET"

tmp=$(mktemp)
local_src="$(dirname "$0")/../$ASSET"
if [ -f "$local_src" ]; then cp "$local_src" "$tmp"; else curl -fsSL "$BASE/$ASSET" -o "$tmp"; fi
[ -f "$DST" ] && ! cmp -s "$tmp" "$DST" && cp "$DST" "$DST.bak" && echo "backup: $DST.bak"
mv "$tmp" "$DST"; chmod +x "$DST"

cp "$SET" "$SET.bak-statusline"
tmp=$(mktemp)
jq '.statusLine={"type":"command","command":"sh ~/.claude/statusline-command.sh","padding":0}' "$SET" > "$tmp" && mv "$tmp" "$SET"
echo "status bar installed, restart Claude Code"
