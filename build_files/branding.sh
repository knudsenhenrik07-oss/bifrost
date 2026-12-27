#!/bin/bash
# Ger systemet Bifrosts utseende i stället för Bazzites.
# Bilder, tema och ikoner ligger i system_files/. Här ändras det som Bazzite
# redan har ställt in. Varje steg kontrolleras, så att bygget stannar om
# Bazzite flyttar eller byter namn på något.

set -ouex pipefail

# Visa vad som gick fel direkt på GitHubs sammanfattningssida.
trap 'echo "::error title=branding.sh rad ${LINENO}::${BASH_COMMAND%%[[:cntrl:]]*}"' ERR

share=/usr/share/bifrost
theme=org.bifrost.desktop

# Byter ut en rad i en fil och kontrollerar att bytet gick igenom.
set_line() { # fil, regex för raden, ny rad
    grep -qE "$2" "$1"
    sed -Ei "s|$2|$3|" "$1"
    grep -qxF -- "$3" "$1"
}

### Systemets namn
# ID, VARIANT_ID och image-info.json är oförändrade: Bazzites verktyg letar
# efter dem.
release=/usr/lib/os-release
set_line $release '^NAME=.*' 'NAME="Bifrost"'
set_line $release '^PRETTY_NAME=.*' 'PRETTY_NAME="Bifrost"'
set_line $release '^LOGO=.*' 'LOGO=bifrost-logo'
set_line $release '^DEFAULT_HOSTNAME=.*' 'DEFAULT_HOSTNAME="bifrost"'
set_line $release '^HOME_URL=.*' 'HOME_URL="https://github.com/knudsenhenrik07-oss/bifrost"'
set_line $release '^BUG_REPORT_URL=.*' 'BUG_REPORT_URL="https://github.com/knudsenhenrik07-oss/bifrost/issues"'
sed -i 's|^BOOTLOADER_NAME="Bazzite|BOOTLOADER_NAME="Bifrost|' $release
grep -q '^ID=bazzite$' /usr/lib/os-release

cat > /etc/xdg/kcm-about-distrorc <<'EOF'
[General]
LogoPath=/usr/share/icons/hicolor/scalable/places/bifrost-logo.svg
Name=Bifrost
Website=https://github.com/knudsenhenrik07-oss/bifrost
Variant=Byggd på Bazzite
EOF

### Typsnitt för runorna i terminalen
dnf5 install -y google-noto-sans-runic-fonts

### Tema, bakgrund och ikoner i Plasma
set_line /etc/xdg/kdeglobals '^LookAndFeelPackage=.*' "LookAndFeelPackage=$theme"
set_line /etc/xdg/kdeglobals '^DefaultProfile=.*' 'DefaultProfile=Bifrost.profile'

wallpaper=/usr/share/wallpapers/Bifrost-Runor/contents/images/3840x2160.jpg
login=/usr/share/wallpapers/Bifrost-Login/contents/images/3840x2160.jpg
test -s $wallpaper
test -s $login

# Låsskärmen
cat > /etc/xdg/kscreenlockerrc <<EOF
[Greeter][Wallpaper][org.kde.image][General]
Image=file://$login
PreviewImage=file://$login
EOF

# Inloggningsskärmen (Plasma Login Manager)
rpm -q plasma-login-manager
test -f /usr/lib/plasmalogin/defaults.conf
cat > /usr/lib/plasmalogin/defaults.conf <<EOF
[Greeter]
WallpaperPluginId=org.bifrost.login

[Greeter][Wallpaper][org.kde.image][General]
Image=file://$login
PreviewImage=file://$login
EOF

gtk-update-icon-cache -f -t /usr/share/icons/hicolor

### Välkomsttexten i terminalen och fastfetch
for file in template.md template.sv.md; do
    test -f /usr/share/ublue-os/motd/$file
    cp $share/motd/$file /usr/share/ublue-os/motd/$file
done

fastfetch=/usr/share/ublue-os/bazzite/fastfetch.jsonc
python3 - $fastfetch <<'EOF'
import re, sys
path = sys.argv[1]
text = open(path).read()
logo = '''"logo": {
        "type": "file",
        "source": "/usr/share/bifrost/logo.txt",
        "color": {
            "1": "38;5;203", "2": "38;5;209", "3": "38;5;221", "4": "38;5;78",
            "5": "38;5;75", "6": "38;5;63", "7": "38;5;135", "8": "38;5;230"
        }
    }'''
text, count = re.subn(r'"logo": \{.*?\{.*?\}\s*\}', logo, text, count=1, flags=re.S)
assert count == 1, "hittade inte loggan i fastfetch.jsonc"
open(path, "w").write(text)
EOF
fastfetch -c $fastfetch --pipe false > /tmp/fastfetch.txt
grep -q Bifrost /tmp/fastfetch.txt

### Startskärmen (Plymouth)
# Temat bygger på Fedoras "spinner", som även kan fråga efter lösenord till
# krypterade diskar. Bara loggan, placeringen och bakgrunden är våra.
spinner=/usr/share/plymouth/themes/spinner
plymouth=/usr/share/plymouth/themes/bifrost
mkdir -p $plymouth
cp $spinner/*.png $plymouth/
cp $share/plymouth/watermark.png $plymouth/watermark.png
sed -E \
    -e '/^Name\[/d' \
    -e 's|^Name=.*|Name=Bifrost|' \
    -e 's|^Description=.*|Description=Bifrosts runa under regnbågsbron|' \
    -e "s|^ImageDir=.*|ImageDir=$plymouth|" \
    -e 's|^WatermarkVerticalAlignment=.*|WatermarkVerticalAlignment=.32|' \
    -e 's|^(Dialog\|Title)VerticalAlignment=.*|\1VerticalAlignment=.72|' \
    -e 's|^VerticalAlignment=.*|VerticalAlignment=.80|' \
    -e 's|^Background(Start\|End)Color=.*|Background\1Color=0x08090c|' \
    $spinner/spinner.plymouth > $plymouth/bifrost.plymouth
grep -qx "ImageDir=$plymouth" $plymouth/bifrost.plymouth
set_line /usr/share/plymouth/plymouthd.defaults '^Theme=.*' 'Theme=bifrost'
test "$(plymouth-set-default-theme)" = bifrost

# Startskärmen ligger i initramfs, så den byggs om på samma sätt som i
# Bazzite (build_files/build-initramfs.sh). Innehållet jämförs med Bazzites:
# saknas något stannar bygget, så att en trasig start aldrig publiceras.
kernel=$(basename "$(echo /usr/lib/modules/*/vmlinuz | xargs -n1 dirname)")
initramfs=/usr/lib/modules/$kernel/initramfs.img
test -s "$initramfs"
list_files() { lsinitrd "$1" | awk '$1 ~ /^[-l]/ { print $9 }' | grep -vE 'plymouth/themes/|^$' | sort -u; }
list_files "$initramfs" > /tmp/before
cp /usr/lib/os-release /tmp/os-release
sed -Ei '/^((OSTREE_)?(IMAGE_)?VERSION|PRETTY_NAME|BUILD_ID|BOOTLOADER_NAME|IMAGE_ID)=/d' /usr/lib/os-release
# /root pekar på /var/roothome, som Bazzite har städat bort. Dracut behöver den.
root_home=$(realpath -m /root)
made_root_home=
if [[ ! -d "$root_home" ]]; then
    mkdir -p "$root_home"
    made_root_home=1
fi
DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "$kernel" --reproducible --add fido2 -f "$initramfs"
cp /tmp/os-release /usr/lib/os-release
if [[ -n "$made_root_home" ]]; then rm -rf "$root_home"; fi
chmod 0600 "$initramfs"
list_files "$initramfs" > /tmp/after
wc -l /tmp/before /tmp/after
test "$(wc -l < /tmp/before)" -gt 500
missing=$(comm -23 /tmp/before /tmp/after)
if [[ -n "$missing" ]]; then
    echo "::error title=initramfs saknar filer::$(echo "$missing" | head -20 | tr '\n' ' ')"
    exit 1
fi
# Hela listan läses först: grep -q i ett rör avbryter lsinitrd och ger felkod 141.
lsinitrd "$initramfs" > /tmp/after-full
grep -q 'plymouth/themes/bifrost/watermark.png' /tmp/after-full
