pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Widgets
import Caelestia
import Caelestia.Config
import qs.components
import qs.components.filedialog
import qs.services
import qs.utils

Item {
    id: root

    required property DrawerVisibilities visibilities
    readonly property bool needsKeyboard: (content.item as Content)?.needsKeyboard ?? false
    readonly property DashboardState dashState: DashboardState {
        reloadableId: "dashboardState"
    }
    readonly property FileDialog facePicker: FileDialog {
        title: qsTr("Select a profile picture")
        filterLabel: qsTr("Image files")
        filters: Images.validImageExtensions
        onAccepted: path => {
            if (CUtils.copyFile(Qt.resolvedUrl(path), Qt.resolvedUrl(`${Paths.home}/.face`)))
                Quickshell.execDetached(["notify-send", "-a", "caelestia-shell", "-u", "low", "-h", `STRING:image-path:${path}`, "Profile picture changed", `Profile picture changed to ${Paths.shortenHome(path)}`]);
            else
                Quickshell.execDetached(["notify-send", "-a", "caelestia-shell", "-u", "critical", "Unable to change profile picture", `Failed to change profile picture to ${Paths.shortenHome(path)}`]);
        }
    }

    readonly property real nonAnimHeight: state === "visible" ? ((content.item as Content)?.nonAnimHeight ?? 0) : 0
    readonly property bool shouldBeActive: visibilities.dashboard && Config.dashboard.enabled
    // --- Isla dinamica (island-kit) ---
    // Compacta = pildora con la hora pegada al borde superior; expandida = dashboard.
    // El fondo (blob) sigue el tamano de este panel, asi que la transicion es liquida.
    readonly property bool islandShown: Config.dashboard.enabled && (!Island.hidden || shouldBeActive)
    property real expand: shouldBeActive ? 1 : 0
    property real hoverProg: pillHover.hovered ? 1 : 0
    property real lastFullHeight: 380
    readonly property real fullWidth: content.implicitWidth || 854 // Hard coded fallback for first open
    readonly property real fullHeight: content.implicitHeight || lastFullHeight
    // --- Actividades en vivo (island-live): musica, grabacion y aviso de cancion ---
    readonly property var player: Players.active
    readonly property bool mediaOn: Island.showMedia && !!player && player.isPlaying
    readonly property bool recOn: Island.showRecording && Recorder.running
    readonly property real pillPad: Tokens.padding.normal + 2
    readonly property real leftW: mediaOn ? 24 : 0
    readonly property real rightW: recOn ? recLabel.implicitWidth + 15 : (mediaOn ? 17 : 0)
    property real leftWAnim: leftW
    property real rightWAnim: rightW
    property bool popup: false
    property real popupProg: (popup && !shouldBeActive) ? 1 : 0
    property int recSeconds: 0
    property var eq: [7, 12, 9]
    readonly property string recText: `${Math.floor(recSeconds / 60)}:${String(recSeconds % 60).padStart(2, "0")}`
    readonly property real compactWidth: Math.max(Island.pillMinWidth, clockText.implicitWidth + leftWAnim + rightWAnim + pillPad * 2)
    readonly property real popupWidth: Math.min(340, Math.max(compactWidth, titleText.implicitWidth + leftWAnim + pillPad * 2 + 8))
    readonly property real pillWidth: compactWidth + (popupWidth - compactWidth) * popupProg + Island.hoverGrow * hoverProg
    readonly property real pillHeight: Island.pillHeight
    property real offsetScale: islandShown ? 0 : 1

    visible: offsetScale < 1
    clip: expand < 0.999
    anchors.topMargin: (-implicitHeight - 5) * offsetScale
    implicitHeight: Math.max(1, pillHeight + (fullHeight - pillHeight) * expand)
    implicitWidth: Math.max(1, pillWidth + (fullWidth - pillWidth) * expand)
    opacity: 1 - offsetScale

    Behavior on offsetScale {
        Anim {
            type: Anim.DefaultSpatial
        }
    }

    Behavior on expand {
        Anim {
            type: Anim.DefaultSpatial
        }
    }

    Behavior on hoverProg {
        Anim {
            type: Anim.FastSpatial
        }
    }

    Connections {
        function onImplicitHeightChanged(): void {
            if (content.implicitHeight > 0)
                root.lastFullHeight = content.implicitHeight;
        }

        target: content
    }

    HoverHandler {
        id: pillHover

        enabled: root.expand < 0.5 && !FocusLock.locked
        cursorShape: Qt.PointingHandCursor
    }

    TapHandler {
        enabled: root.expand < 0.5 && !FocusLock.locked && Island.clickMode
        onTapped: root.visibilities.dashboard = true
    }

    Behavior on leftWAnim {
        Anim {
            type: Anim.FastSpatial
        }
    }

    Behavior on rightWAnim {
        Anim {
            type: Anim.FastSpatial
        }
    }

    Behavior on popupProg {
        Anim {
            type: Anim.DefaultSpatial
        }
    }

    Timer {
        id: popupTimer

        interval: Island.popupMs
        onTriggered: root.popup = false
    }

    Timer {
        interval: 1000
        repeat: true
        running: root.recOn && !Recorder.paused
        onTriggered: root.recSeconds++
    }

    // Ecualizador escalonado (3 saltos por segundo): evita animaciones continuas y carga de GPU.
    Timer {
        interval: 330
        repeat: true
        running: root.mediaOn && !root.recOn && root.expand < 0.05 && root.offsetScale < 1
        onTriggered: root.eq = [3 + Math.random() * 11, 3 + Math.random() * 11, 3 + Math.random() * 11]
    }

    Connections {
        function onRunningChanged(): void {
            if (!Recorder.running)
                root.recSeconds = 0;
        }

        target: Recorder
    }

    Connections {
        function onPostTrackChanged(): void {
            if (Island.trackPopup && root.mediaOn && !root.shouldBeActive) {
                root.popup = true;
                popupTimer.restart();
            }
        }

        target: root.player
    }

    Item {
        id: pillContent

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: root.pillHeight
        opacity: Math.max(0, 1 - root.expand * 2.5)

        ClippingRectangle {
            anchors.left: parent.left
            anchors.leftMargin: root.pillPad
            anchors.verticalCenter: parent.verticalCenter
            width: 18
            height: 18
            radius: 9
            color: Qt.alpha(Colours.palette.m3onSurface, 0.15)
            visible: root.leftWAnim > 1
            opacity: Math.min(1, root.leftWAnim / 24)

            Image {
                id: artImage

                anchors.fill: parent
                source: root.player ? Players.getArtUrl(root.player) : ""
                sourceSize.width: 36
                sourceSize.height: 36
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }

            StyledText {
                anchors.centerIn: parent
                visible: artImage.status !== Image.Ready
                text: "♪"
                color: Colours.palette.m3onSurface
                font.pointSize: 9
            }
        }

        StyledText {
            id: clockText

            anchors.horizontalCenter: parent.horizontalCenter
            anchors.horizontalCenterOffset: (root.leftWAnim - root.rightWAnim) / 2
            anchors.verticalCenter: parent.verticalCenter
            opacity: 1 - root.popupProg
            text: `${Time.hourStr}:${Time.minuteStr}${Time.amPmStr ? " " + Time.amPmStr : ""}`
            color: Colours.palette.m3onSurface
            font.pointSize: 10
            font.bold: true
        }

        StyledText {
            id: titleText

            anchors.horizontalCenter: parent.horizontalCenter
            anchors.horizontalCenterOffset: (root.leftWAnim - root.rightWAnim) / 2
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(0, Math.min(implicitWidth, root.pillWidth - root.leftWAnim - root.rightWAnim - root.pillPad * 2))
            opacity: root.popupProg
            elide: Text.ElideRight
            text: root.player ? `${root.player.trackArtist} - ${root.player.trackTitle}` : ""
            color: Colours.palette.m3onSurface
            font.pointSize: 10
        }

        Row {
            anchors.right: parent.right
            anchors.rightMargin: root.pillPad
            anchors.verticalCenter: parent.verticalCenter
            spacing: 5
            visible: root.recOn
            opacity: Math.min(1, root.rightWAnim / 17)

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 8
                height: 8
                radius: 4
                color: "#ff5252"
            }

            StyledText {
                id: recLabel

                text: root.recText
                color: Colours.palette.m3onSurface
                font.pointSize: 9
            }
        }

        Row {
            anchors.right: parent.right
            anchors.rightMargin: root.pillPad
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            visible: root.mediaOn && !root.recOn
            opacity: Math.min(1, root.rightWAnim / 17)

            Repeater {
                model: 3

                Rectangle {
                    required property int index

                    anchors.verticalCenter: parent.verticalCenter
                    width: 3
                    height: root.eq[index]
                    radius: 1.5
                    color: Colours.palette.m3onSurface
                }
            }
        }
    }

    Loader {
        id: content

        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        opacity: Math.max(0, Math.min(1, (root.expand - 0.3) / 0.5))

        active: root.shouldBeActive || root.expand > 0.01

        sourceComponent: Content {
            visibilities: root.visibilities
            dashState: root.dashState
            facePicker: root.facePicker
        }
    }
}
