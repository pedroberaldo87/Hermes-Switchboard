#!/bin/bash
# Roda os testes. Precisa do código do Hermes em nucleo-hermes/ e do plugin do Claude em directsdk/. Tudo o que instala fica em ~/.cache/hermes-switchboard.
set -o pipefail
CASA="$HOME/.cache/hermes-switchboard"
livre() { df -k "$CASA" | awk 'NR==2{printf "%.1f", $4/1048576}'; }
mkdir -p "$CASA"
export HOME="$CASA" PIP_CACHE_DIR="$CASA/pip" npm_config_cache="$CASA/npm" PYTHONDONTWRITEBYTECODE=1
export PATH="/usr/local/bin:/usr/bin:/bin"
echo "disco livre no começo: $(livre) GB"
awk -v l="$(livre)" 'BEGIN{exit !(l<12)}' && { echo "menos de 12 GB livres: parei"; exit 3; }
if [ ! -x "$CASA/venv/bin/python" ]; then
  python3 -m venv "$CASA/venv" && "$CASA/venv/bin/pip" -q install -r testes/requisitos.txt || exit 4
fi
codigo=0
# As dependências da tela vêm antes: um teste do motor também as usa.
( cd testes && cp pacote.json package.json && { [ -d "$CASA/node_modules" ] || { npm install --silent --no-audit --no-fund && cp -R node_modules "$CASA/"; }; } \
  && { [ -d node_modules ] || ln -s "$CASA/node_modules" node_modules; } ) || exit 5
echo "== lint"; "$CASA/venv/bin/ruff" check --line-length 135 --select E,F,B,W,UP --ignore UP031 plugin testes || codigo=1
echo "== python"; "$CASA/venv/bin/python" -m pytest testes -q --tb=short -p no:cacheprovider "$@" || codigo=1
echo "== tela"; ( cd testes && node --test --test-force-exit tela.test.mjs ) || codigo=1
echo "disco livre no fim: $(livre) GB"
exit $codigo
