#!/bin/bash
set -e

PKG_NAME="instarller"
DEFAULT_VERSION="1.0.0"
BUILD_DIR="./deb_build"
ARCH="all"

get_git_version() {
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        git describe --tags --dirty --always 2>/dev/null | sed 's/^v//' | tr '_' '-'
    fi
}

PKG_VERSION="${VERSION:-$(get_git_version)}"
if [ -z "$PKG_VERSION" ]; then
    PKG_VERSION="$DEFAULT_VERSION"
fi

echo "=== Iniciando processo de empacotamento Debian ==="
echo "Versão do pacote: $PKG_VERSION"

# 1. Clean previous build dirs
if [ -d "$BUILD_DIR" ]; then
    echo "Limpando diretório de compilação antigo..."
    rm -rf "$BUILD_DIR"
fi

# 2. Create directory structure
echo "Criando estrutura de pastas..."
mkdir -p "$BUILD_DIR/DEBIAN"
mkdir -p "$BUILD_DIR/usr/bin"
mkdir -p "$BUILD_DIR/usr/share/applications"
mkdir -p "$BUILD_DIR/usr/share/instarller"
mkdir -p "$BUILD_DIR/usr/share/pixmaps"
mkdir -p "$BUILD_DIR/usr/share/icons/hicolor/256x256/apps"

# 3. Create DEBIAN/control file
echo "Criando arquivo DEBIAN/control..."
cat << EOF > "$BUILD_DIR/DEBIAN/control"
Package: $PKG_NAME
Version: $PKG_VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: Geovane <geovane@workspace>
Depends: python3, python3-pyqt5, python3-gi, policykit-1
Description: Instalar programas .tar no Linux de forma integrada
 Instarller e uma ferramenta grafica que detecta automaticamente a
 distribuicao Linux e o ambiente de desktop (DE) do usuario para
 extrair e configurar atalhos de programas distribuídos em tarballs.
EOF

# 4. Create launcher script
echo "Criando script inicializador em /usr/bin/instarller..."
cat << 'EOF' > "$BUILD_DIR/usr/bin/instarller"
#!/bin/bash
APP_DIR="/usr/share/instarller"
cd "$APP_DIR"
exec -a instarller python3 "$APP_DIR/main.py" "$@"
EOF
chmod 755 "$BUILD_DIR/usr/bin/instarller"

# 5. Create desktop shortcut
echo "Criando arquivo desktop..."
cat << EOF > "$BUILD_DIR/usr/share/applications/instarller.desktop"
[Desktop Entry]
Version=$PKG_VERSION
Type=Application
Name=Instarller
Comment=Instalar programas compactados (.tar) com integração automática
Exec=/usr/bin/instarller
Icon=instarller
StartupWMClass=Instarller
Terminal=false
Categories=System;Utility;
StartupNotify=true
EOF
chmod 644 "$BUILD_DIR/usr/share/applications/instarller.desktop"

# 6. Copy application files
echo "Copiando arquivos de código fonte..."
cp main.py "$BUILD_DIR/usr/share/instarller/"
cp ui.py "$BUILD_DIR/usr/share/instarller/"
cp detector.py "$BUILD_DIR/usr/share/instarller/"
cp installer_engine.py "$BUILD_DIR/usr/share/instarller/"
cp knowledge_base.py "$BUILD_DIR/usr/share/instarller/"
cp icon.png "$BUILD_DIR/usr/share/pixmaps/instarller.png"
cp icon.png "$BUILD_DIR/usr/share/icons/hicolor/256x256/apps/instarller.png"

# 7. Correct permissions for all files
echo "Ajustando permissões de arquivos..."
find "$BUILD_DIR/usr" -type d -exec chmod 755 {} \;
find "$BUILD_DIR/usr" -type f -not -name "instarller" -exec chmod 644 {} \;
chmod 755 "$BUILD_DIR/usr/share/instarller/main.py"
chmod 755 "$BUILD_DIR/usr/share/instarller/installer_engine.py"
chmod 755 "$BUILD_DIR/DEBIAN"
chmod 644 "$BUILD_DIR/DEBIAN/control"

# 8. Add maintainer scripts
cat << 'EOF' > "$BUILD_DIR/DEBIAN/postinst"
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
exit 0
EOF
chmod 755 "$BUILD_DIR/DEBIAN/postinst"

# 9. Build package
echo "Compilando pacote .deb..."
dpkg-deb --build "$BUILD_DIR" "${PKG_NAME}_${PKG_VERSION}_${ARCH}.deb"

# 10. Clean up build directory
echo "Limpando diretório de trabalho temporário..."
rm -rf "$BUILD_DIR"

echo "=== Sucesso! Pacote gerado: ${PKG_NAME}_${PKG_VERSION}_${ARCH}.deb ==="
