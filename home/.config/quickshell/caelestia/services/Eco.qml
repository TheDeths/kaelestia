pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import Caelestia
import Caelestia.Config
import qs.services
import qs.utils

// Modo reposo/ahorro (eco-kit): sin sudo. El trabajo de sistema lo hace ~/.local/bin/eco-mode.
Singleton {
    id: root

    property alias enabled: props.enabled

    readonly property string script: `${Quickshell.env("HOME")}/.local/bin/eco-mode`

    function setDynamicConfs(): void {
        // Menos trabajo de composicion: sin animaciones, desenfoque ni sombras (huecos y bordes igual).
        Quickshell.execDetached(["hyprctl", "eval", "hl.config({ animations = { enabled = false }, decoration = { shadow = { enabled = false }, blur = { enabled = false } } })"]);
    }

    onEnabledChanged: {
        if (enabled) {
            setDynamicConfs();
            Quickshell.execDetached([script, "on"]);
            if (GlobalConfig.utilities.toasts.gameModeChanged)
                Toaster.toast(qsTr("Eco mode enabled"), qsTr("Power saver profile, 60 Hz, dimmed screen and paused visuals"), "bedtime");
        } else {
            Quickshell.execDetached([script, "off"]);
            if (!GameMode.enabled)
                Quickshell.execDetached(["hyprctl", "reload"]);
            if (GlobalConfig.utilities.toasts.gameModeChanged)
                Toaster.toast(qsTr("Eco mode disabled"), qsTr("Settings restored"), "bedtime");
        }
    }

    PersistentProperties {
        id: props

        property bool enabled: false

        reloadableId: "ecoMode"
    }

    // Tras recargar la configuracion de Hyprland (p. ej. al salir de Game mode) se reaplica.
    Connections {
        function onConfigReloaded(): void {
            if (props.enabled) {
                root.setDynamicConfs();
                Quickshell.execDetached([root.script, "reapply"]);
            }
        }

        target: Hypr
    }

    // Si el shell se reinicia con el modo reposo activo, lo recupera del estado guardado.
    FileView {
        path: `${Paths.state}/eco.json`
        onLoaded: {
            try {
                if (JSON.parse(text()).active === true && !props.enabled)
                    props.enabled = true;
            } catch (e) {
                console.warn("Eco: invalid eco.json");
            }
        }
    }

    IpcHandler {
        function isEnabled(): bool {
            return props.enabled;
        }

        function toggle(): void {
            props.enabled = !props.enabled;
        }

        function enable(): void {
            props.enabled = true;
        }

        function disable(): void {
            props.enabled = false;
        }

        target: "eco"
    }
}
