// SPDX-License-Identifier: GPL-3.0-or-later
// The performance-mode key's banner as a program of its own (fenestra-shell --hotkey-banner,
// fenestra-hotkey-banner.service): the same surfaces as the shell's (OemBanner, Osd), but nothing
// the taskbar is doing, or waiting for, can hold it back. The lock screen's copy stays with the
// shell (LockOsd, not used here: it takes a bus name).
import QtQuick
import Fenestra.Shell

Item {
    id: root
    // Held by a QtObject, as in Main.qml.
    property QtObject surfaces: QtObject {
        property OemBanner oem: OemBanner { targetScreen: Qt.application.screens[0] }
        property Osd osd: Osd { targetScreen: Qt.application.screens[0] }
    }
    // Drawn once, fully transparent, at sign-in: the first press then finds the surface, the font
    // and the shaders ready instead of loading them on a busy PC.
    readonly property bool samsung: PerformanceMode.vendor === "samsung-galaxybook"
    function warmUp() {
        const w = samsung ? surfaces.oem : surfaces.osd
        const p = PerformanceMode.profile || "balanced"
        w.contentItem.opacity = 0
        if (samsung) { w.text = PerformanceMode.label(p); w.picture = PerformanceMode.icon(p, Theme.dark) }
        w.visible = true
        warming = true
    }
    function endWarmUp() {
        if (!warming) return
        warming = false
        const w = samsung ? surfaces.oem : surfaces.osd
        w.visible = false
        w.contentItem.opacity = 1
    }
    property bool warming: false
    Timer { interval: 700; running: root.warming; onTriggered: root.endWarmUp() }
    Component.onCompleted: warmUp()
    Connections {
        target: PerformanceMode
        function onKeyChanged(profile) {
            root.endWarmUp()
            const glyph = profile === "performance" ? "\uec4a" : profile === "balanced" ? "\uec49" : "\uec48"
            if (PerformanceMode.vendor === "samsung-galaxybook")
                root.surfaces.oem.show(PerformanceMode.label(profile), PerformanceMode.icon(profile, Theme.dark), glyph)
            else
                root.surfaces.osd.showText("performance", PerformanceMode.label(profile), glyph)
        }
    }
}
