#!/usr/bin/env bash
# check_links.sh <path>... — extract and probe every link in the given files/directories.
# Output: one line per unique link: "<verdict> <http_code> <url> [note]"
# Verdicts: OK, OK-API (405/403, alive), DEAD (NXDOMAIN), PARKED?, CHECK (unclear), INTERNAL (verify in repo)
set -u
[ $# -ge 1 ] || { echo "usage: $0 <file-or-dir>..." >&2; exit 2; }

links=$(grep -rhoE '\]\(([^)]+)\)|https?://[^ )"`<\\]+' "$@" 2>/dev/null \
  | sed -E 's/^\]\(([^)]+)\)$/\1/' | sed -E 's/[.,;:]+$//' | sort -u)

[ -n "$links" ] || { echo "no links found"; exit 0; }

while IFS= read -r u; do
  case "$u" in
    /*) echo "INTERNAL -   $u  (verify target exists in repo content)" ;;
    http*)
      code=$(curl -sIL --max-time 12 -o /dev/null -w '%{http_code}' "$u" 2>/dev/null)
      case "$code" in
        2*)
          # ponytail: parked-domain heuristic — tiny body or /lander redirect
          size=$(curl -sL --max-time 12 "$u" 2>/dev/null | head -c 2048 | wc -c)
          if [ "$size" -lt 300 ]; then echo "PARKED? $code $u  (body ${size}B — check for registrar lander)"
          else echo "OK $code $u"; fi ;;
        403|405) echo "OK-API $code $u  (bot-protected or POST-only endpoint — alive)" ;;
        000)
          host=$(echo "$u" | sed -E 's|https?://([^/]+).*|\1|')
          dns=$(curl -s --max-time 10 "https://dns.google/resolve?name=${host}&type=A" 2>/dev/null | grep -o '"Status":[0-9]*' | head -1)
          if [ "$dns" = '"Status":3' ]; then echo "DEAD 000 $u  (NXDOMAIN — find a replacement)"
          else echo "CHECK 000 $u  (no response; DNS ${dns:-unknown} — retry or check apex domain)"; fi ;;
        *) echo "CHECK $code $u" ;;
      esac ;;
    *) echo "SKIP -   $u" ;;
  esac
done <<< "$links"
