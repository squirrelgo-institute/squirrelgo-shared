#!/usr/bin/env bash
# Copy the shared SquirrelGo files into every app in this checkout that uses
# them. This repo is mounted as a submodule at SquirrelGo-Apps/shared.
# Usage: SquirrelGo-Apps/shared/tools/sync-shared.sh          copy
#        SquirrelGo-Apps/shared/tools/sync-shared.sh --check  fail if any copy is out of date (CI)
set -euo pipefail
cd "$(dirname "$0")/../.."
C=squirrelgo-characters
users() {
  case "$1" in
    suite.js) echo "$C/squirrelgo-kana $C/squirrelgo-bopomofo $C/squirrelgo-alphabets $C/squirrelgo-kanji $C/squirrelgo-klingon squirrelgo-dictionary squirrelgo-phrasebook squirrelgo-orthodox-bible" ;;
    strokes.js | writepad.js) echo "$C/squirrelgo-kana $C/squirrelgo-alphabets $C/squirrelgo-klingon" ;;
    pad.js) echo "$C/squirrelgo-kana $C/squirrelgo-alphabets" ;;
    speech.js) echo "$C/squirrelgo-kana $C/squirrelgo-alphabets $C/squirrelgo-kanji" ;;
  esac
}
check=0
[[ "${1:-}" == "--check" ]] && check=1
stale=0
for file in suite.js strokes.js writepad.js pad.js speech.js; do
  for app in $(users "$file"); do
    [ -d "$app/www" ] || continue
    dest="$app/www/js/$file"
    if (( check )); then
      if ! cmp -s "shared/$file" "$dest"; then
        echo "out of date: $dest (run SquirrelGo-Apps/shared/tools/sync-shared.sh)"; stale=1
      fi
    else
      cp "shared/$file" "$dest"; echo "synced $dest"
    fi
  done
done
for main in $(find . -path '*/android/app/src/main/java/*/MainActivity.java' ! -path './archive/*' ! -path './shared/*' | sort); do
  dir=$(dirname "$main")
  pkg=$(sed -n 's/^package \(.*\);$/\1/p' "$main")
  dest="$dir/SafeArea.java"
  want=$(sed "1s/^package .*;$/package $pkg;/" shared/android/SafeArea.java)
  if (( check )); then
    if [[ "$want" != "$(cat "$dest" 2>/dev/null)" ]]; then echo "out of date: ${dest#./}"; stale=1; fi
  else
    printf '%s\n' "$want" > "$dest"; echo "synced ${dest#./}"
  fi
done
exit "$stale"
