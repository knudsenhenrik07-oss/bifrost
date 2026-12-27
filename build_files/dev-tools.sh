#!/bin/bash
# Installerar utvecklingsverktygen i Bifrost.
# Varje dagligt bygge hämtar de senaste versionerna, så verktygen
# uppdateras tillsammans med resten av systemet.

set -ouex pipefail

# Visa vad som gick fel direkt på GitHubs sammanfattningssida.
trap 'echo "::error title=dev-tools.sh rad ${LINENO}::${BASH_COMMAND%%[[:cntrl:]]*}"' ERR

packages=(
    # Git och GitHub
    git
    git-lfs
    gh

    # Containrar (podman och distrobox finns redan i Bazzite)
    podman-compose

    # Python (python3 och pip finns redan i Bazzite)
    uv
    python3-devel

    # Node.js 24 (LTS). Fedoras paket "nodejs" ger äldre Node 22 utan npm,
    # så versionen anges här. -bin-paketen ger kommandona node, npm och npx.
    nodejs24
    nodejs24-bin
    nodejs24-npm-bin

    # Rust
    rust
    cargo
    clippy
    rustfmt
    rust-analyzer

    # Go
    golang

    # C/C++, behövs också av många Python-, Node- och Rust-paket
    gcc
    gcc-c++
    make
    cmake

    # Småverktyg
    jq
    ripgrep
    ShellCheck
)
dnf5 install -y "${packages[@]}"

# VS Code från Microsofts eget paketförråd. Förrådet är avstängt i den
# färdiga imagen och används bara här. Paketets signatur kontrolleras.
cat > /etc/yum.repos.d/vscode.repo <<'EOF'
[code]
name=Visual Studio Code
baseurl=https://packages.microsoft.com/yumrepos/vscode
enabled=0
gpgcheck=1
gpgkey=https://packages.microsoft.com/keys/microsoft.asc
EOF
dnf5 install -y --enable-repo=code code
# Paketets installationsskript kan slå på förrådet, så stäng av det igen.
sed -i 's/^enabled=1/enabled=0/' /etc/yum.repos.d/vscode*.repo

# Stoppa bygget om något verktyg saknas eller inte startar.
export HOME=/tmp
git --version
git lfs version
gh --version
podman --version
podman-compose --version
distrobox --version
python3 --version
uv --version
node --version
npm --version
rustc --version
cargo --version
go version
gcc --version
cmake --version
rpm -q code
test -x /usr/bin/code
