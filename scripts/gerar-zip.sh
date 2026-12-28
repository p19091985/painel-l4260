#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
versao=$(cat VERSION)
mkdir -p dist
# Apenas os fontes versionados. Não inclui a base de perfis ou o bundle privado.
git archive --format=zip --prefix="Painel-L4260-$versao/" -o "dist/Painel-L4260-$versao.zip" HEAD
