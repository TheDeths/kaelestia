pragma ComponentBehavior: Bound

import ".."
import "../../components"
import QtQuick
import QtQuick.Layouts
import Caelestia.Config
import qs.components
import qs.components.containers
import qs.components.controls
import qs.services

// Ajustes de fondo (video-wallpaper-tweaks). Se aplican al instante.
CollapsibleSection {
    id: root

    title: qsTr("Wallpaper effects")
    showBackground: true

    SectionContainer {
        contentSpacing: Tokens.spacing.normal

        RowLayout {
            Layout.fillWidth: true

            StyledText {
                text: qsTr("Reset all to default")
                font.pointSize: Tokens.font.size.normal
            }

            Item {
                Layout.fillWidth: true
            }

            IconButton {
                icon: "restart_alt"
                type: IconButton.Text
                onClicked: WallpaperTweaks.reset()
            }
        }
    }

    TweakSlider {
        sliderLabel: qsTr("Speed (0 = paused)")
        sliderValue: WallpaperTweaks.speed * 100
        minValue: 0
        maxValue: 200
        unit: "%"
        onEdited: v => WallpaperTweaks.set("speed", v / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Video volume (0 = mute)")
        sliderValue: WallpaperTweaks.volume * 100
        enabled: WallpaperTweaks.hasWallpaperAudio
        opacity: enabled ? 1 : 0.5
        minValue: 0
        maxValue: 100
        unit: "%"
        onEdited: v => WallpaperTweaks.set("volume", Math.round(v) / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Brightness")
        sliderValue: WallpaperTweaks.brightness * 100
        minValue: -100
        maxValue: 100
        onEdited: v => WallpaperTweaks.set("brightness", v / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Contrast")
        sliderValue: WallpaperTweaks.contrast * 100
        minValue: -100
        maxValue: 100
        onEdited: v => WallpaperTweaks.set("contrast", v / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Saturation (-100 = black and white)")
        sliderValue: WallpaperTweaks.saturation * 100
        minValue: -100
        maxValue: 100
        onEdited: v => WallpaperTweaks.set("saturation", v / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Blur")
        sliderValue: WallpaperTweaks.blur * 100
        minValue: 0
        maxValue: 100
        onEdited: v => WallpaperTweaks.set("blur", v / 100)
    }

    TweakSlider {
        sliderLabel: qsTr("Theme tint")
        sliderValue: WallpaperTweaks.tint * 100
        minValue: 0
        maxValue: 100
        onEdited: v => WallpaperTweaks.set("tint", v / 100)
    }

    // --- Lectura en vivo (fase 2): solo mide con la seccion desplegada ---
    Binding {
        target: WallpaperTweaks
        property: "statsEnabled"
        value: root.expanded
    }

    SectionContainer {
        contentSpacing: Tokens.spacing.small

        StyledText {
            Layout.fillWidth: true
            text: qsTr("Live info")
            font.pointSize: Tokens.font.size.normal
            font.weight: 500
        }

        StyledText {
            Layout.fillWidth: true
            visible: !WallpaperTweaks.isVideoWallpaper
            text: qsTr("Image wallpaper (nothing to play)")
            color: Colours.palette.m3outline
            font.pointSize: Tokens.font.size.small
        }

        StyledText {
            Layout.fillWidth: true
            visible: WallpaperTweaks.isVideoWallpaper
            text: qsTr("File: %1").arg(WallpaperTweaks.videoInfo !== "" ? WallpaperTweaks.videoInfo : "…")
            color: Colours.palette.m3onSurfaceVariant
            font.pointSize: Tokens.font.size.small
        }

        StyledText {
            Layout.fillWidth: true
            visible: WallpaperTweaks.isVideoWallpaper
            text: qsTr("Playing: %1 fps (measured)").arg(WallpaperTweaks.measuredFps.toFixed(0))
            color: Colours.palette.m3onSurfaceVariant
            font.pointSize: Tokens.font.size.small
        }

        StyledText {
            Layout.fillWidth: true
            text: qsTr("Monitor: %1 Hz").arg(Math.round(Hypr.focusedMonitor?.lastIpcObject?.refreshRate ?? 0))
            color: Colours.palette.m3onSurfaceVariant
            font.pointSize: Tokens.font.size.small
        }

        StyledText {
            Layout.fillWidth: true
            visible: WallpaperTweaks.isVideoWallpaper
            text: WallpaperTweaks.videoPlaying ? qsTr("State: playing") : qsTr("State: paused")
            color: Colours.palette.m3onSurfaceVariant
            font.pointSize: Tokens.font.size.small
        }
    }

    component TweakSlider: SectionContainer {
        id: tw

        required property string sliderLabel
        required property real sliderValue
        property real minValue: 0
        property real maxValue: 100
        property string unit: ""

        signal edited(real v)

        contentSpacing: Tokens.spacing.normal

        SliderInput {
            Layout.fillWidth: true

            label: tw.sliderLabel
            value: tw.sliderValue
            from: tw.minValue
            to: tw.maxValue
            suffix: tw.unit
            validator: IntValidator {
                bottom: tw.minValue
                top: tw.maxValue
            }
            formatValueFunction: val => Math.round(val).toString()
            parseValueFunction: text => parseInt(text)

            onValueModified: newValue => tw.edited(newValue)
        }
    }
}
