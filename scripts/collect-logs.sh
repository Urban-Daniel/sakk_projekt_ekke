#!/usr/bin/env bash
# Hibakereséshez: összegyűjti a konténerek állapotát és naplóit egyetlen fájlba.
# Futtatás a projekt gyökeréből: ./scripts/collect-logs.sh  -> debug.txt (a tokeneket és jelszavakat maszkolja)
set -u
out=debug.txt
{
  echo "== docker compose ps =="; docker compose ps
  for s in backend worker db redis web; do
    echo; echo "== $s (utolsó 120 sor) =="; docker compose logs --tail 120 "$s" 2>&1
  done
  echo; echo "== stockfish a backendben =="; docker compose exec -T backend sh -c 'ls -l /usr/games/stockfish && echo uci | timeout 3 /usr/games/stockfish | head -3' 2>&1
} 2>&1 | sed -E 's/(password|token|secret|api_key)([=:" ]+)[^ ",]+/\1\2***/Ig; s/Bearer [A-Za-z0-9._~+\/=-]+/Bearer ***/g' > "$out"
echo "Kész: $out (másold be a beszélgetésbe)"
