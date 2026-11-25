pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.utils

// Isla dinamica (island-kit): estado, medidas e IPC.
Singleton {
    id: root

    property bool hidden: false // pildora oculta (SUPER+D sigue abriendo el dashboard)
    property bool clickMode: true // true: se abre con clic; false: con el raton encima (clasico)

    // Medidas de la pildora compacta (px)
    readonly property real pillHeight: 30
    readonly property real pillMinWidth: 84
    readonly property real hoverGrow: 10

    // Actividades en vivo (island-live)
    readonly property bool showMedia: true
    readonly property bool showRecording: true
    readonly property bool trackPopup: true
    readonly property int popupMs: 3500

    readonly property string file: `${Paths.state}/island.json`

    function setHidden(value: bool): void {
        hidden = value;
        saveTimer.restart();
    }

    function setClickMode(value: bool): void {
        clickMode = value;
        saveTimer.restart();
    }

    IpcHandler {
        function toggle(): void {
            root.setHidden(!root.hidden);
        }

        function hide(): void {
            root.setHidden(true);
        }

        function show(): void {
            root.setHidden(false);
        }

        function click(enabled: bool): void {
            root.setClickMode(enabled);
        }

        function status(): string {
            return (root.hidden ? "hidden" : "shown") + ", " + (root.clickMode ? "click" : "hover");
        }

        target: "island"
    }

    FileView {
        id: store

        path: root.file
        onLoaded: {
            try {
                const d = JSON.parse(text());
                if (typeof d.hidden === "boolean")
                    root.hidden = d.hidden;
                if (typeof d.clickMode === "boolean")
                    root.clickMode = d.clickMode;
            } catch (e) {
                console.warn("Island: invalid island.json, using defaults");
            }
        }
    }

    Timer {
        id: saveTimer

        interval: 400
        onTriggered: store.setText(JSON.stringify({
            hidden: root.hidden,
            clickMode: root.clickMode
        }, null, 2))
    }
}
