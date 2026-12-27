// Visas medan skrivbordet laddas: loggan tonas in och ordet BIFROST följer efter.
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    color: "#08090c"

    property int stage

    onStageChanged: {
        if (stage == 5) {
            fadeOut.running = true;
        }
    }

    Item {
        id: content
        anchors.fill: parent

        Image {
            id: logo
            readonly property real size: Math.round(root.height * 0.26)
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round(root.height * 0.30)
            width: size
            height: size
            sourceSize: Qt.size(size, size)
            source: "file:///usr/share/icons/hicolor/scalable/places/bifrost-logo.svg"
            opacity: 0
            OpacityAnimator on opacity {
                from: 0
                to: 1
                duration: 700
                easing.type: Easing.InOutQuad
            }
        }

        Image {
            id: wordmark
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round(root.height * 0.62)
            width: Math.round(root.height * 0.30)
            height: Math.round(width * 124 / 714)
            sourceSize: Qt.size(width, height)
            source: "file:///usr/share/bifrost/bifrost-wordmark.svg"
            opacity: 0
            SequentialAnimation on opacity {
                PauseAnimation { duration: 400 }
                OpacityAnimator {
                    from: 0
                    to: 0.9
                    duration: 900
                    easing.type: Easing.InOutQuad
                }
            }
        }
    }

    OpacityAnimator {
        id: fadeOut
        running: false
        target: content
        from: 1
        to: 0
        duration: Kirigami.Units.veryLongDuration
        easing.type: Easing.InOutQuad
    }
}
