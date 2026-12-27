#!/bin/bash
# Körs som root i en Fedora-container av test-utseende.yml.
set -euo pipefail

if [[ "${1:-}" != session ]]; then
    dnf install -y --setopt=install_weak_deps=False \
        plasma-desktop plasma-workspace kwin kactivitymanagerd breeze-icon-theme \
        plasma-breeze spectacle mesa-dri-drivers mesa-libEGL libglvnd-gles glib2 dbus-daemon procps-ng \
        google-noto-sans-fonts hicolor-icon-theme gtk-update-icon-cache qt6-qtsvg util-linux kf6-kimageformats >/dev/null
    cp -a /src/system_files/. /
    # Som i branding.sh: utan ny cache hittar Plasma inte ikonerna.
    gtk-update-icon-cache -f -t /usr/share/icons/hicolor
    # Bazzites utgångsläge
    cp /usr/share/wallpapers/Bifrost-Natt/contents/images/3840x2160.jpg /usr/share/wallpapers/convergence.jpg
    cp -r /usr/share/plasma/look-and-feel/org.kde.breezedark.desktop /usr/share/plasma/look-and-feel/com.valve.vapor.desktop
    sed -i 's/org.kde.breezedark.desktop/com.valve.vapor.desktop/' /usr/share/plasma/look-and-feel/com.valve.vapor.desktop/metadata.json
    useradd -m henrik
    install -d -o henrik -m 700 /run/user/1000
    chmod 777 /out
    chmod a+rw /dev/dri/*
    exec runuser -u henrik -- env -i PATH=/usr/bin HOME=/home/henrik LANG=C.UTF-8 \
        XDG_RUNTIME_DIR=/run/user/1000 dbus-run-session -- bash "$0" session
fi

export XDG_CURRENT_DESKTOP=KDE KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1
# Samma sökväg som startplasma sätter: temat sparas i kdedefaults.
export XDG_CONFIG_DIRS=$HOME/.config/kdedefaults:/etc/xdg
export LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1
cd /out
config=$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc
show_logs() {
    if [[ $? -ne 0 ]]; then
        tail -n 25 /out/*.log
        cat "$config" || true
    fi
}
trap show_logs EXIT
trap 'echo "Fel på rad $LINENO: $BASH_COMMAND"' ERR

kwin_wayland --virtual --width 1920 --height 1080 --no-lockscreen --socket wayland-9 >kwin.log 2>&1 &
for _ in {1..20}; do
    [[ -S "$XDG_RUNTIME_DIR/wayland-9" ]] && break
    sleep 1
done
export WAYLAND_DISPLAY=wayland-9 QT_QPA_PLATFORM=wayland
kwriteconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage com.valve.vapor.desktop
/usr/libexec/kactivitymanagerd >/dev/null 2>&1 &
sleep 1
plasmashell --no-respawn >plasmashell.log 2>&1 &
sleep 15

evaluate() {
    gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell \
        --method org.kde.PlasmaShell.evaluateScript "$1"
}
evaluate 'desktops().forEach(d => { d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"]; d.writeConfig("Image", "/usr/share/wallpapers/convergence.jpg"); d.reloadConfig(); });
panels().forEach(p => p.widgets("org.kde.plasma.kickoff").forEach(w => { w.currentConfigGroup = ["General"]; w.writeConfig("icon", "distributor-logo-steamdeck"); w.reloadConfig(); }));'
sleep 3
spectacle -b -n -f -o /out/1-bazzite.png
grep -q convergence "$config"

/usr/libexec/bifrost-user-setup
sleep 6
spectacle -b -n -f -o /out/2-bifrost.png
grep -q 'Image=file:///usr/share/wallpapers/Bifrost-Runor/' "$config"
grep -q 'icon=bifrost-start' "$config"
test -n "$(kiconfinder6 bifrost-start)"
if grep -q convergence "$config"; then exit 1; fi
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = BifrostDark
test "$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage)" = org.bifrost.desktop
test -e "$HOME/.local/share/bifrost/utseende-1"

# En egen bakgrund ska få vara kvar, även om skriptet körs igen.
plasma-apply-wallpaperimage /usr/share/wallpapers/Bifrost-Natt
rm "$HOME/.local/share/bifrost/utseende-1"
/usr/libexec/bifrost-user-setup
grep -q 'Bifrost-Natt' "$config"
echo "Utseendet är rätt."
kill "$(jobs -p | head -1)"
