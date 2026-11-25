pragma Singleton

import Quickshell
import Quickshell.Io

// Bloqueo de los paneles que se abren con el raton (focus-lock.py).
// Con locked = true, Interactions.qml ignora el raton; los atajos de teclado siguen funcionando.
Singleton {
    id: root

    property bool locked: false

    function setLocked(value: bool): void {
        locked = value;
        Quickshell.execDetached(["notify-send", "-t", "2000", "Modo Focus", value ? "Pestañas bloqueadas 🔒" : "Pestañas reactivadas 🔓"]);
    }

    IpcHandler {
        function toggle(): void {
            root.setLocked(!root.locked);
        }

        function lock(): void {
            root.setLocked(true);
        }

        function unlock(): void {
            root.setLocked(false);
        }

        function status(): string {
            return root.locked ? "locked" : "unlocked";
        }

        target: "focuslock"
    }
}
