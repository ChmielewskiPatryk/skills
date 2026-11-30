#!/bin/sh
# Keeps "⏳ <session title>" in the terminal title while a Bash tool runs.
# Claude Code redraws its own title constantly, so a background loop reasserts ours.
# Usage: title-hook.sh start|stop  (hook JSON on stdin)
in=$(cat)
sid=$(printf '%s' "$in" | jq -r '.session_id // "x"')
flag="/tmp/claude-title-$sid"
if [ "$1" = stop ]; then rm -f "$flag"; exit 0; fi

tr=$(printf '%s' "$in" | jq -r '.transcript_path // empty')
title=$(grep '"type":"ai-title"' "$tr" 2>/dev/null | tail -1 | jq -r '.aiTitle // empty')
[ -n "$title" ] || title=$(basename "$(printf '%s' "$in" | jq -r '.cwd // empty')")

# hooks have no controlling tty → find ancestor (claude) whose stdin is a pts
p=$$
while [ "$p" -gt 1 ]; do
  t=$(readlink "/proc/$p/fd/0" 2>/dev/null)
  case "$t" in /dev/pts/*) break;; esac
  p=$(awk '{print $4}' "/proc/$p/stat" 2>/dev/null) || exit 0
done
[ "$p" -gt 1 ] || exit 0

touch "$flag"
# shortcut: one flag per session, parallel Bash calls stop the loop when the first finishes
setsid sh -c 'while [ -f "$1" ] && kill -0 "$2" 2>/dev/null; do printf "\033]0;⏳ %s\007" "$3" > "$4"; sleep 0.1; done' _ "$flag" "$p" "$title" "$t" </dev/null >/dev/null 2>&1 &
exit 0
