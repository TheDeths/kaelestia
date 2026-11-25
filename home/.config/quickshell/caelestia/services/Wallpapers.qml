pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import Caelestia.Config
import Caelestia.Models
import qs.services
import qs.utils

Searcher {
    id: root

    readonly property string currentNamePath: `${Paths.state}/wallpaper/path.txt`
    readonly property list<string> smartArg: GlobalConfig.services.smartScheme ? [] : ["--no-smart"]

    property bool showPreview: false
    readonly property string current: showPreview ? previewPath : actualCurrent
    property string previewPath
    property string actualCurrent
    property bool previewColourLock

    // --- Fondos animados (video-wallpaper-kit) ---
    // Las imagenes se listan como siempre; los videos se reproducen en
    // modules/background/Wallpaper.qml. El gif cuenta como animado.
    readonly property list<string> imageExts: ["jpg", "jpeg", "png", "webp", "tif", "tiff", "svg", "bmp"]
    readonly property list<string> videoExts: ["mp4", "webm", "mkv", "mov", "gif"]
    readonly property string thumbDir: `${Quickshell.env("HOME")}/.cache/caelestia/video-thumbs`
    // Milisegundos que hay que quedarse en un video del carrusel para que empiece a sonar.
    property int previewDwellMs: 400
    property string previewTarget

    function extOf(path: string): string {
        const i = path.lastIndexOf(".");
        return i < 0 ? "" : path.slice(i + 1).toLowerCase();
    }

    function isVideo(path: string): bool {
        const e = extOf(path);
        return videoExts.some(v => v === e);
    }

    function isMedia(path: string): bool {
        const e = extOf(path);
        return isVideo(path) || imageExts.some(v => v === e);
    }

    // Ruta del fotograma de un video (lo genera caelestia-video-thumb).
    function thumbFor(path: string): string {
        return `${thumbDir}/${path.replace(/\//g, "%")}.jpg`;
    }

    function mediaEntries(): var {
        const src = wallpapers.entries;
        const out = [];
        for (let i = 0; i < src.length; i++) {
            if (isMedia(src[i].path))
                out.push(src[i]);
        }
        return out;
    }

    Timer {
        id: previewDwell

        interval: root.previewDwellMs
        onTriggered: root.previewPath = root.previewTarget
    }

    function setWallpaper(path: string): void {
        actualCurrent = path;
        Quickshell.execDetached(["caelestia", "wallpaper", "-f", path, ...smartArg]);
    }

    function preview(path: string): void {
        previewTarget = path;
        if (isVideo(path)) {
            // Primero el fotograma fijo; el video arranca si te quedas en el.
            previewPath = thumbFor(path);
            previewDwell.restart();
        } else {
            previewDwell.stop();
            previewPath = path;
        }
        showPreview = true;

        if (Colours.scheme === "dynamic")
            getPreviewColoursProc.running = true;
    }

    function stopPreview(): void {
        previewDwell.stop();
        showPreview = false;
        if (!previewColourLock)
            Colours.showPreview = false;
    }

    list: mediaEntries()
    key: "relativePath"
    useFuzzy: GlobalConfig.launcher.useFuzzy.wallpapers
    extraOpts: useFuzzy ? ({}) : ({
            forward: false
        })

    IpcHandler {
        function get(): string {
            return root.actualCurrent;
        }

        function set(path: string): void {
            root.setWallpaper(path);
        }

        function list(): string {
            return root.list.map(w => w.path).join("\n");
        }

        target: "wallpaper"
    }

    FileView {
        path: root.currentNamePath
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            root.actualCurrent = text().trim();
            root.previewColourLock = false;
        }
    }

    FileSystemModel {
        id: wallpapers

        recursive: true
        path: Paths.wallsdir
        filter: FileSystemModel.Files
    }

    Process {
        id: getPreviewColoursProc

        command: ["caelestia", "wallpaper", "-p", root.previewTarget, ...root.smartArg]
        stdout: StdioCollector {
            onStreamFinished: {
                Colours.load(text, true);
                Colours.showPreview = true;
            }
        }
    }
}
