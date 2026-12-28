#!/usr/bin/env bash
set -euo pipefail
umask 022
cd "$(dirname "$0")"
versao=$(cat VERSION)
out="$PWD/dist"
mkdir -p "$out"
p=$(mktemp -d)
trap 'rm -rf -- "$p"' EXIT
chmod 755 "$p"
mkdir -p "$p"/DEBIAN "$p"/usr/share/{painel-l4260,applications,icons/hicolor/scalable/apps} "$p"/usr/bin
cat > "$p"/DEBIAN/control <<END
Package: painel-l4260
Version: $versao
Section: utils
Priority: optional
Architecture: all
Maintainer: Painel L4260 <painel-l4260@example.invalid>
Depends: python3 (>= 3.10), python3-tk, python3-cups, python3-pil, python3-pil.imagetk, python3-pikepdf (>= 5), python3-reportlab, cups-client, cups-ipp-utils, poppler-utils, fonts-dejavu-core, xdg-utils
Recommends: cups, printer-driver-escpr
Suggests: epson-printer-utility
Description: Painel independente para EcoTank L4260 com CUPS e ESC/P-R
 Configura filas ESC/P-R e IPP, envia documentos PDF, gerencia perfis
 e oferece manutenção assistida para impressoras EcoTank no Linux.
END
cat > "$p"/usr/share/applications/painel-l4260.desktop <<'END'
[Desktop Entry]
Type=Application
Name=Painel L4260
GenericName=Preferências de impressão
Comment=Configure a Epson EcoTank L4260 com o driver ESC/P-R
Exec=/usr/bin/painel-l4260
Icon=painel-l4260
Terminal=false
Categories=Settings;HardwareSettings;Printing;
Keywords=Epson;CUPS;L4260;Impressora;
StartupWMClass=Painell4260
END
cat > "$p"/usr/share/icons/hicolor/scalable/apps/painel-l4260.svg <<'END'
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 50 50">
<rect width="50" height="50" rx="11" fill="#1756ca"/>
<path fill="white" d="M13 8h24v9H13zM7 19h36v15h-5v-7H12v7H7zM14 29h22v13H14z"/>
<circle cx="38" cy="23" r="2" fill="#1756ca"/>
<path stroke="#1756ca" stroke-width="2" d="M17 33h16M17 37h16"/>
</svg>
END
cat > "$p"/usr/bin/painel-l4260 <<'END'
#!/bin/sh
exec /usr/bin/python3 -B /usr/share/painel-l4260/painel.py "$@"
END
chmod 755 "$p"/usr/bin/painel-l4260
appdir="$p/usr/share/painel-l4260"
install -m 644 README.md VERSION Teste_de_impressao_A4.pdf teste-a4.png main.py painel.py impressora.py manutencao.py "$appdir/"
while IFS= read -r -d '' arquivo; do
    install -D -m 644 "$arquivo" "$appdir/$arquivo"
done < <(find app -type f \( -name '*.py' -o -name '*.test' \) -print0)
mkdir -p "$p/usr/share/painel-l4260/docs"
install -m 644 docs/*.png docs/*.md "$p/usr/share/painel-l4260/docs/"
desktop-file-validate "$p/usr/share/applications/painel-l4260.desktop"
dpkg-deb --root-owner-group -Zgzip --build "$p" "$out/painel-l4260_${versao}_all.deb"
