#!/bin/sh
# Installs the "⏳ <session title>" terminal-title hook (shown while a Bash tool runs). Linux/WSL only.
# Usage: sh install/title-hook.sh   or   curl -fsSL <raw-url>/install/title-hook.sh | sh
set -e
BASE=${SKILLS_BASE:-https://raw.githubusercontent.com/ChmielewskiPatryk/skills/main}
ASSET=plugins/claude-setup/skills/install-common-things/assets/title-hook.sh
DIR="$HOME/.claude"; DST="$DIR/title-hook.sh"; SET="$DIR/settings.json"

command -v jq >/dev/null || { echo "jq is required (apt-get install jq / brew install jq)" >&2; exit 1; }
mkdir -p "$DIR"; [ -f "$SET" ] || echo '{}' > "$SET"

tmp=$(mktemp)
local_src="$(dirname "$0")/../$ASSET"
if [ -f "$local_src" ]; then cp "$local_src" "$tmp"; else curl -fsSL "$BASE/$ASSET" -o "$tmp"; fi
[ -f "$DST" ] && ! cmp -s "$tmp" "$DST" && cp "$DST" "$DST.bak" && echo "backup: $DST.bak"
mv "$tmp" "$DST"; chmod +x "$DST"

cp "$SET" "$SET.bak-title"
tmp=$(mktemp)
# drops earlier title-hook entries first, so re-running does not duplicate them
jq 'def put($ev; $arg):
      .hooks[$ev] = ([(.hooks[$ev] // [])[] | select([.hooks[]?.command // "" | contains("title-hook.sh")] | any | not)]
        + [{"matcher":"Bash","hooks":[{"type":"command","command":"sh ~/.claude/title-hook.sh \($arg)","timeout":5}]}]);
    put("PreToolUse"; "start") | put("PostToolUse"; "stop") | put("PostToolUseFailure"; "stop")' "$SET" > "$tmp" && mv "$tmp" "$SET"
echo "title hook installed, restart Claude Code"
