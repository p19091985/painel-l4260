#!/usr/bin/env bash
# Exercita o dpkg sem acesso root e sem gravar na instalação do sistema.
set -euo pipefail
cd "$(dirname "$0")/.."
versao=$(cat VERSION)
deb="dist/painel-l4260_${versao}_all.deb"
raiz=$(mktemp -d)
trap 'rm -rf -- "$raiz"' EXIT
banco="$raiz/var/lib/dpkg"
mkdir -p "$banco"/{updates,info,parts,triggers}
# O banco temporário precisa apenas dos metadados das dependências diretas.
while IFS= read -r dependencia; do
    dpkg-query --status "$dependencia" >> "$banco/status"
    printf '\n' >> "$banco/status"
    nome=$(dpkg-query --show --showformat='${binary:Package}' "$dependencia")
    touch "$banco/info/$nome.list"
done < <(dpkg-deb --field "$deb" Depends | tr ',' '\n' | awk '{print $1}')
export XDG_DATA_HOME="$raiz/dados"
mkdir -p "$XDG_DATA_HOME/painel-l4260"
echo preservar > "$XDG_DATA_HOME/painel-l4260/marcador"
pacote() {
    dpkg --root="$raiz" --log="$raiz/dpkg.log" --force-not-root --no-triggers "$@"
}
if [[ $# -gt 0 ]]; then
    pacote --install "$1"
fi
pacote --install "$deb"
test "$(dpkg-query --admindir="$banco" -W -f='${Version}' painel-l4260)" = "$versao"
test -x "$raiz/usr/bin/painel-l4260"
test -s "$raiz/usr/share/icons/hicolor/scalable/apps/painel-l4260.svg"
desktop-file-validate "$raiz/usr/share/applications/painel-l4260.desktop"
cmp Teste_de_impressao_A4.pdf "$raiz/usr/share/painel-l4260/Teste_de_impressao_A4.pdf"
(
    cd "$raiz/usr/share/painel-l4260"
    xvfb-run -a /usr/bin/python3 -B - <<'PY'
import tkinter as tk
from painel import Painel
r = tk.Tk()
painel = Painel(r, True)
def conferir():
    if painel.ocupado:
        r.after(50, conferir)
    else:
        painel.fechar()
r.after(150, conferir)
r.mainloop()
PY
)
pacote --remove painel-l4260
test ! -e "$raiz/usr/bin/painel-l4260"
test -f "$XDG_DATA_HOME/painel-l4260/marcador"
