pragma ComponentBehavior: Bound

import QtQuick
import QtMultimedia
import QtQuick.Effects
import Quickshell
import Quickshell.Hyprland
import Caelestia.Config
import qs.components
import qs.components.filedialog
import qs.components.images
import qs.services
import qs.utils

Item {
    id: root

    property string source: Wallpapers.current
    property Image current: one
    property bool completed

    // --- Ajustes de fondo (video-wallpaper-tweaks) ---
    // Con todos los ajustes por defecto no se activa ninguna capa: el fondo se pinta como siempre.
    layer.enabled: WallpaperTweaks.effectsActive
    layer.effect: MultiEffect {
        brightness: WallpaperTweaks.brightness
        contrast: WallpaperTweaks.contrast
        saturation: WallpaperTweaks.saturation
        blurEnabled: WallpaperTweaks.blur > 0
        blur: WallpaperTweaks.blur
        blurMax: 64
        colorization: WallpaperTweaks.tint
        colorizationColor: Colours.palette.m3primary
    }

    // --- Fondos animados (video-wallpaper-kit) ---
    // Poner a false para que el video no se pause nunca.
    property bool pauseWhenCovered: true

    // Hay una ventana maximizada o a pantalla completa en el workspace activo
    // de este monitor: el fondo no se ve, asi que se pausa el video.
    readonly property bool covered: {
        if (!pauseWhenCovered)
            return false;
        const screen = (QsWindow.window as QsWindow)?.screen;
        const ws = screen ? Hyprland.monitorFor(screen)?.activeWorkspace : null;
        if (!ws)
            return false;
        if (ws.lastIpcObject?.hasfullscreen)
            return true;
        return ws.toplevels.values.some(t => (t.lastIpcObject?.fullscreen ?? 0) > 0);
    }

    // El shell no refresca solo el estado de pantalla completa de las ventanas.
    Connections {
        function onRawEvent(event: HyprlandEvent): void {
            if (event.name.startsWith("fullscreen")) {
                Hyprland.refreshToplevels();
                Hyprland.refreshWorkspaces();
            }
        }

        target: Hyprland
    }

    readonly property bool isVideo: {
        if (!source)
            return false

        const s = source.toLowerCase()
        return s.endsWith(".mp4")
            || s.endsWith(".webm")
            || s.endsWith(".mkv")
            || s.endsWith(".mov")
            || s.endsWith(".gif")
    }

    readonly property list<string> wallpaperFilters: Images.validImageExtensions.concat([
        ".mp4",
        ".webm",
        ".mkv",
        ".mov",
    ])

    // Fondos animados (fix1): isVideo puede ir un paso por detras de source, asi que
    // aqui la decision se toma SIEMPRE desde source, no desde isVideo.
    function isVideoPath(s: string): bool {
        const l = s.toLowerCase();
        return l.endsWith(".mp4") || l.endsWith(".webm") || l.endsWith(".mkv") || l.endsWith(".mov") || l.endsWith(".gif");
    }

    function refresh(): void {
        if (!source) {
            current = null;
            return;
        }

        completed = true;

        if (isVideoPath(source)) {
            current = null;
            return;
        }

        if (current === one)
            two.update();
        else
            one.update();
    }

    onSourceChanged: refresh()

    Component.onCompleted: {
        if (source)
            Qt.callLater(() => {
                completed = true;

                if (!isVideo)
                    one.update();
            });
    }

    QtObject {
        id: wallpaperAudioState

        readonly property bool hasAudio: root.isVideo && player.hasAudio
            && player.mediaStatus !== MediaPlayer.NoMedia
            && player.mediaStatus !== MediaPlayer.LoadingMedia
            && player.mediaStatus !== MediaPlayer.InvalidMedia
        readonly property bool shouldPlay: player.shouldPlay

        Component.onCompleted: WallpaperTweaks.registerAudioPlayer(wallpaperAudioState)
        Component.onDestruction: WallpaperTweaks.unregisterAudioPlayer(wallpaperAudioState)
    }

    AudioOutput {
        id: wallpaperAudio

        muted: true
        Component.onCompleted: Qt.callLater(() => {
            if (!player.audioOutput)
                player.audioOutput = wallpaperAudio;
        })
    }

    // Reutiliza la salida del kit si el reproductor ya tiene una configurada.
    Binding {
        target: player.audioOutput
        property: "volume"
        value: WallpaperTweaks.volume
    }

    Binding {
        target: player.audioOutput
        property: "muted"
        value: WallpaperTweaks.volume === 0 || WallpaperTweaks.playingAudio !== wallpaperAudioState
    }

    MediaPlayer {
        id: player

        readonly property bool shouldPlay: root.isVideo && !root.covered && WallpaperTweaks.speed > 0 && !GameMode.enabled && !Eco.enabled

        source: root.isVideo ? root.source : ""
        autoPlay: shouldPlay
        loops: MediaPlayer.Infinite
        playbackRate: WallpaperTweaks.speed > 0 ? WallpaperTweaks.speed : 1

        onShouldPlayChanged: {
            if (shouldPlay)
                play();
            else if (playbackState === MediaPlayer.PlayingState)
                pause();
        }
        onMediaStatusChanged: {
            if (mediaStatus !== MediaPlayer.LoadedMedia)
                return;

            // Recien cargado: arrancar de forma explicita (autoPlay no es fiable aqui) o,
            // si hay algo encima, quedarse en el primer fotograma.
            if (shouldPlay)
                play();
            else
                pause();
        }

        audioOutput: AudioOutput {
            muted: true
        }

        videoOutput: videoWallpaper
    }

    VideoOutput {
        id: videoWallpaper

        anchors.fill: parent
        visible: root.isVideo
        fillMode: VideoOutput.PreserveAspectCrop
    }

    // --- Lectura de fps (video-wallpaper-tweaks2): solo cuenta con la seccion desplegada ---
    Connections {
        function onVideoFrameChanged(): void {
            WallpaperTweaks.frameCount++;
        }

        target: WallpaperTweaks.statsEnabled ? videoWallpaper.videoSink : null
    }

    Binding {
        target: WallpaperTweaks
        property: "videoPlaying"
        value: player.playbackState === MediaPlayer.PlayingState
    }

    Loader {
        asynchronous: true
        anchors.fill: parent

        active: root.completed && !root.source

        sourceComponent: StyledRect {
            color: Colours.palette.m3surfaceContainer

            Row {
                anchors.centerIn: parent
                spacing: Tokens.spacing.large

                MaterialIcon {
                    text: "sentiment_stressed"
                    color: Colours.palette.m3onSurfaceVariant
                    font.pointSize: Tokens.font.size.extraLarge * 5
                }

                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: Tokens.spacing.small

                    StyledText {
                        text: qsTr("Wallpaper missing?")
                        color: Colours.palette.m3onSurfaceVariant
                        font.pointSize: Tokens.font.size.extraLarge * 2
                        font.bold: true
                    }

                    StyledRect {
                        implicitWidth: selectWallText.implicitWidth + Tokens.padding.large * 2
                        implicitHeight: selectWallText.implicitHeight + Tokens.padding.small * 2

                        radius: Tokens.rounding.full
                        color: Colours.palette.m3primary

                        FileDialog {
                            id: dialog

                            title: qsTr("Select a wallpaper")
                            filterLabel: qsTr("Image and video files")
                            filters: root.wallpaperFilters
                            onAccepted: path => Wallpapers.setWallpaper(path)
                        }

                        StateLayer {
                            radius: parent.radius
                            color: Colours.palette.m3onPrimary
                            onClicked: dialog.open()
                        }

                        StyledText {
                            id: selectWallText

                            anchors.centerIn: parent

                            text: qsTr("Set it now!")
                            color: Colours.palette.m3onPrimary
                            font.pointSize: Tokens.font.size.large
                        }
                    }
                }
            }
        }
    }

    Img {
        id: one
        visible: !root.isVideo
    }

    Img {
        id: two
        visible: !root.isVideo
    }

    component Img: CachingImage {
        id: img

        function update(): void {
            if (root.isVideoPath(root.source))
                return;

            if (path === root.source)
                root.current = this;
            else
                path = root.source;
        }

        anchors.fill: parent

        opacity: 0
        scale: Wallpapers.showPreview ? 1 : 0.8

        onStatusChanged: {
            if (status === Image.Ready)
                root.current = this;
        }

        states: State {
            name: "visible"
            when: root.current === img

            PropertyChanges {
                img.opacity: 1
                img.scale: 1
            }
        }

        transitions: Transition {
            Anim {
                target: img
                properties: "opacity,scale"
            }
        }
    }
}
