#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
out="$PWD/dist"
mkdir -p "$out"
p=$(mktemp -d)
trap 'rm -rf -- "$p"' EXIT
chmod 755 "$p"
mkdir -p "$p"/DEBIAN "$p"/usr/share/{painel-l4260,applications,icons/hicolor/scalable/apps} "$p"/usr/bin
cat > "$p"/DEBIAN/control <<'END'
Package: painel-l4260
Version: 1.1.0
Section: utils
Priority: optional
Architecture: all
Maintainer: Painel L4260 <painel-l4260@example.invalid>
Depends: python3 (>= 3.8), python3-tk, cups-client
Recommends: printer-driver-escpr
Description: Painel independente para EcoTank L4260 com CUPS e ESC/P-R
 Permite ajustar papel, qualidade e cores, imprimir PDFs e testar a fila
 EPSON_L4260_ESCPR. Requer que a fila já esteja configurada.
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
StartupWMClass=PainelL4260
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
install -m 644 README.md Teste_de_impressao_A4.pdf teste-a4.png painel.py impressora.py manutencao.py "$p/usr/share/painel-l4260/"
mkdir -p "$p/usr/share/painel-l4260/docs"
install -m 644 docs/*.png "$p/usr/share/painel-l4260/docs/"
desktop-file-validate "$p/usr/share/applications/painel-l4260.desktop"
dpkg-deb --root-owner-group -Zgzip --build "$p" "$out/painel-l4260_1.1.0_all.deb"
