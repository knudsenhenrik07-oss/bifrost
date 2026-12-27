// Bakgrunden på inloggningsskärmen.
// Plasma suddar ut bakgrunden när lösenordsrutan visas. Ordet BIFROST ska
// synas hela tiden, så det flyttas ut ur den yta som suddas. Om det inte går
// ligger ordet kvar i bakgrunden, och inloggningen fungerar som vanligt.
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root

    Rectangle {
        anchors.fill: parent
        color: "#08090c"
    }

    Image {
        anchors.fill: parent
        source: "file:///usr/share/wallpapers/Bifrost-Login/contents/images/3840x2160.jpg"
        fillMode: Image.PreserveAspectCrop
        sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
        asynchronous: false
    }

    Image {
        id: wordmark
        source: "file:///usr/share/bifrost/bifrost-wordmark.svg"
        width: Math.round(Math.min(parent.width * 0.6, parent.height * 0.36))
        height: Math.round(width * 124 / 714)
        sourceSize: Qt.size(width * Screen.devicePixelRatio, height * Screen.devicePixelRatio)
        anchors.horizontalCenter: parent.horizontalCenter
        // I ringens öppning, men på små skärmar under knapparna för omstart och avstängning
        y: Math.round(Math.max(parent.height * 0.84, parent.height / 2 + 310))
        z: 100
    }

    Window.onWindowChanged: {
        if (Window.window) {
            wordmark.parent = Window.window.contentItem;
        }
    }
}
