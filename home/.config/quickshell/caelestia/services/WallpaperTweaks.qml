pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.utils

// Ajustes de fondo (video-wallpaper-tweaks). Valores por defecto = sin efecto.
Singleton {

    property real volume: 0
    onVolumeChanged: {
        const clamped = isFinite(volume) ? Math.max(0, Math.min(1, volume)) : 0;
        if (clamped !== volume)
            volume = clamped;
    }

    property var audioPlayers: []
    readonly property bool hasWallpaperAudio: audioPlayers.some(player => player && player.hasAudio)
    readonly property QtObject playingAudio: audioPlayers.find(player => player && player.hasAudio && player.shouldPlay) ?? null

    function registerAudioPlayer(player: QtObject): void {
        audioPlayers = audioPlayers.concat([player]);
    }

    function unregisterAudioPlayer(player: QtObject): void {
        audioPlayers = audioPlayers.filter(current => current && current !== player);
    }

    id: root

    property real speed: 1 // 0..2 (0 = pausa)
    property real brightness: 0 // -1..1
    property real contrast: 0 // -1..1
    property real saturation: 0 // -1..1 (-1 = blanco y negro)
    property real blur: 0 // 0..1
    property real tint: 0 // 0..1 (color primario del tema)

    // La capa de efectos solo se activa si algun ajuste de color/desenfoque se aparta del valor por defecto.
    readonly property bool effectsActive: brightness !== 0 || contrast !== 0 || saturation !== 0 || blur > 0 || tint > 0
    readonly property string file: `${Paths.state}/wallpaper/tweaks.json`
    readonly property var keys: ["volume", "speed", "brightness", "contrast", "saturation", "blur", "tint"]
    readonly property var defaults: ({
            volume: 0,
            speed: 1,
            brightness: 0,
            contrast: 0,
            saturation: 0,
            blur: 0,
            tint: 0
        })

    // --- Lectura en vivo (fase 2) ---
    // statsEnabled lo activa la seccion cuando esta desplegada; plegada no se mide nada.
    property bool statsEnabled: false
    property int frameCount: 0 // lo incrementa Wallpaper.qml en cada fotograma de video
    property real measuredFps: 0
    property bool videoPlaying: false
    property string videoInfo: ""
    readonly property bool isVideoWallpaper: Wallpapers.isVideo(Wallpapers.current)

    function refreshInfo(): void {
        if (statsEnabled && isVideoWallpaper)
            probe.running = true;
        else
            videoInfo = "";
    }

    function parseProbe(out: string): void {
        // salida de ffprobe: codec,ancho,alto,fps (p. ej. h264,1920,1080,60/1)
        const p = out.trim().split(",");
        if (p.length < 4) {
            videoInfo = "";
            return;
        }
        const f = p[3].split("/");
        const fps = f.length === 2 && Number(f[1]) > 0 ? Number(f[0]) / Number(f[1]) : Number(p[3]);
        videoInfo = `${p[1]}x${p[2]} · ${p[0]} · ${isFinite(fps) ? fps.toFixed(1) : "?"} fps`;
    }

    onStatsEnabledChanged: {
        frameCount = 0;
        measuredFps = 0;
        refreshInfo();
    }

    Connections {
        function onCurrentChanged(): void {
            root.refreshInfo();
        }

        target: Wallpapers
    }

    Timer {
        property int last: 0

        interval: 1000
        repeat: true
        running: root.statsEnabled
        onTriggered: {
            root.measuredFps = root.frameCount - last;
            last = root.frameCount;
        }
    }

    Process {
        id: probe

        command: ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,avg_frame_rate", "-of", "csv=p=0", Wallpapers.current]
        stdout: StdioCollector {
            onStreamFinished: root.parseProbe(text)
        }
    }

    function set(key: string, value: real): void {
        if (keys.indexOf(key) < 0 || isNaN(value))
            return;
        root[key] = value;
        saveTimer.restart();
    }

    function reset(): void {
        for (const k of keys)
            root[k] = defaults[k];
        saveTimer.restart();
    }

    function toJson(): string {
        const o = {};
        for (const k of keys)
            o[k] = root[k];
        return JSON.stringify(o, null, 2);
    }

    FileView {
        id: store

        path: root.file
        onLoaded: {
            try {
                const d = JSON.parse(text());
                for (const k of root.keys) {
                    if (typeof d[k] === "number" && isFinite(d[k]))
                        root[k] = d[k];
                }
            } catch (e) {
                console.warn("WallpaperTweaks: invalid tweaks.json, using defaults");
            }
        }
    }

    Timer {
        id: saveTimer

        interval: 400
        onTriggered: store.setText(root.toJson())
    }
}
