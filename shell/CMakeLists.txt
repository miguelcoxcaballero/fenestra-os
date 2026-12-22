# Fenestra Shell: the desktop UI of the Fenestra session (KWin compositor).
# SPDX-License-Identifier: GPL-3.0-or-later
cmake_minimum_required(VERSION 3.24)
project(fenestra-shell VERSION 0.1.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
include(GNUInstallDirs)

find_package(Qt6 6.8 REQUIRED COMPONENTS Core Gui Quick DBus WaylandClient WaylandClientPrivate)
find_package(LayerShellQt 6.2 REQUIRED)
find_package(PlasmaWaylandProtocols 1.13 REQUIRED)
find_package(ECM 6.0 REQUIRED NO_MODULE)
find_package(KF6Service 6.10 REQUIRED)
find_package(KF6KIO 6.10 REQUIRED)
find_package(KF6WindowSystem 6.10 REQUIRED)
find_package(KF6NetworkManagerQt 6.10 REQUIRED)
find_package(KF6PulseAudioQt 1.5 REQUIRED)
find_package(KF6GlobalAccel 6.10 REQUIRED)
find_package(KF6Config 6.10 REQUIRED)
find_package(KF6IdleTime 6.10 REQUIRED)
find_package(PolkitQt6-1 0.200 REQUIRED)
list(APPEND CMAKE_MODULE_PATH ${ECM_MODULE_PATH} ${ECM_FIND_MODULE_DIR})
find_package(WaylandScanner REQUIRED)
find_package(QtWaylandScanner REQUIRED)
find_package(Wayland 1.15 REQUIRED COMPONENTS Client)
find_package(PkgConfig REQUIRED)
pkg_check_modules(GWEATHER REQUIRED IMPORTED_TARGET gweather4 gio-2.0)
pkg_check_modules(PIPEWIRE REQUIRED IMPORTED_TARGET libpipewire-0.3)

qt_standard_project_setup(REQUIRES 6.8)

qt_add_executable(fenestra-shell
    src/main.cpp
    src/core/testprobe.cpp src/core/testprobe.h
    src/core/shellsettings.cpp src/core/shellsettings.h
    src/core/theme.cpp src/core/theme.h
    src/core/shellutil.h
    src/core/priority.h
    src/core/shellcontrol.h
    src/core/iconoverrides.cpp src/core/iconoverrides.h
    src/core/tokens.cpp src/core/tokens.h src/core/guard.cpp src/core/guard.h
    src/core/acrylic.cpp src/core/acrylic.h
    src/core/backdrop.cpp src/core/backdrop.h
    src/services/apps.cpp src/services/apps.h
    src/services/taskbarmodel.cpp src/services/taskbarmodel.h
    src/services/weather.cpp src/services/weather.h
    src/services/status.cpp src/services/status.h
    src/services/batteryalerts.cpp src/services/batteryalerts.h
    src/services/performancemode.cpp src/services/performancemode.h
    src/services/recordingblock.cpp src/services/recordingblock.h
    src/services/lockosd.cpp src/services/lockosd.h
    src/services/projection.cpp src/services/projection.h
    src/services/poweridle.cpp src/services/poweridle.h
    src/services/gamepadactivity.cpp src/services/gamepadactivity.h
    src/services/emoji.cpp src/services/emoji.h
    src/services/kbdbacklight.cpp src/services/kbdbacklight.h
    src/services/adaptivecolor.cpp src/services/adaptivecolor.h src/services/adaptivecolormodel.h
    src/services/trayitems.cpp src/services/trayitems.h
    src/services/startservices.cpp src/services/startservices.h
    src/services/search.cpp src/services/search.h
    src/services/notifications.cpp src/services/notifications.h
    src/services/system.cpp src/services/system.h
    src/services/shortcuts.cpp src/services/shortcuts.h
    src/services/polkitagent.cpp src/services/polkitagent.h
    src/services/desktop.cpp src/services/desktop.h
    src/services/kwinintegration.cpp src/services/kwinintegration.h
    src/services/camerawatch.cpp src/services/camerawatch.h
    src/services/windowsmodel.cpp src/services/windowsmodel.h
    src/services/snip.cpp src/services/snip.h
    src/services/screencast.cpp src/services/screencast.h
)

# org_kde_plasma_window_management: window list and control. KWin only offers it to clients whose
# .desktop file lists it in X-KDE-Wayland-Interfaces (data/org.fenestra.Shell.desktop).
# ecm_add_qtwayland_client_protocol generates both the C glue (wayland-scanner) and the Qt wrapper.
set(protocol_sources)
ecm_add_qtwayland_client_protocol(protocol_sources
    PROTOCOL ${PLASMA_WAYLAND_PROTOCOLS_DIR}/plasma-window-management.xml
    BASENAME plasma-window-management)
# zkde_screencast_unstable_v1: live window pictures for the taskbar previews (services/screencast.h),
# also listed in X-KDE-Wayland-Interfaces.
ecm_add_qtwayland_client_protocol(protocol_sources
    PROTOCOL ${PLASMA_WAYLAND_PROTOCOLS_DIR}/zkde-screencast-unstable-v1.xml
    BASENAME zkde-screencast-unstable-v1)
# org_kde_kwin_fake_input: the emoji panel presses Ctrl+V in the focused window (services/emoji.h).
ecm_add_qtwayland_client_protocol(protocol_sources
    PROTOCOL ${PLASMA_WAYLAND_PROTOCOLS_DIR}/fake-input.xml
    BASENAME fake-input)
target_sources(fenestra-shell PRIVATE ${protocol_sources})

set_source_files_properties(qml/design/Strings.qml qml/design/Metrics.qml qml/design/Motion.qml qml/ShellState.qml qml/components/FluentFont.qml
    PROPERTIES QT_QML_SINGLETON_TYPE TRUE)

qt_add_qml_module(fenestra-shell
    URI Fenestra.Shell
    VERSION 1.0
    QML_FILES
        qml/Main.qml
        qml/ShellState.qml
        qml/calendar/CalendarCard.qml
        qml/components/Acrylic.qml
        qml/components/BackdropView.qml
        qml/components/BackdropHost.qml
        qml/components/AcrylicOutline.qml
        qml/components/Card.qml
        qml/components/OverlayScrollBar.qml
        qml/components/SearchBox.qml
        qml/components/ContextMenu.qml
        qml/components/Flyout.qml
        qml/components/FluentFont.qml
        qml/components/FluentGlyph.qml
        qml/components/MenuRow.qml
        qml/components/PopupMotion.qml
        qml/components/ShellPopup.qml
        qml/components/Slider.qml
        qml/components/SymbolicIcon.qml
        qml/design/Metrics.qml
        qml/design/Motion.qml
        qml/design/Strings.qml
        qml/desktop/Desktop.qml
        qml/firstlogin/FirstLoginCurtain.qml
        qml/notifications/NotificationCard.qml
        qml/notifications/NotificationCenter.qml
        qml/notifications/Toasts.qml
        qml/osd/Osd.qml
        qml/osd/InputSwitcher.qml
        qml/osd/EmojiPanel.qml
        qml/osd/OemBanner.qml
        qml/osd/HotkeyBanner.qml
        qml/quicksettings/QuickSettings.qml
        qml/quicksettings/QuickTile.qml
        qml/search/SearchFlyout.qml
        qml/security/ConsentDialog.qml
        qml/security/SecurityScreen.qml
        qml/snip/SnipButton.qml
        qml/snip/SnipOverlay.qml
        qml/snip/SnipToolbar.qml
        qml/start/AppTile.qml
        qml/start/SectionHeader.qml
        qml/start/StartMenu.qml
        qml/taskbar/Clock.qml
        qml/taskbar/SearchButton.qml
        qml/taskbar/TaskButton.qml
        qml/taskbar/TaskPreview.qml
        qml/taskbar/LiveThumbnail.qml
        qml/taskbar/Taskbar.qml
        qml/taskbar/WeatherButton.qml
        qml/taskbar/WidgetsBoard.qml
        qml/taskview/SnapLayouts.qml
        qml/tray/Tray.qml
        qml/tray/TrayButton.qml
    RESOURCES
        qml/snip/icons/snip-rectangle.svg
        qml/snip/icons/snip-window.svg
        qml/snip/icons/snip-screen.svg
        qml/snip/icons/snip-freeform.svg
        qml/snip/icons/snip-close.svg
)

# design/tokens.json, built in (see src/core/tokens.h).
qt_add_resources(fenestra-shell "design_tokens"
    PREFIX "/design"
    BASE "${CMAKE_CURRENT_SOURCE_DIR}/../design"
    FILES "${CMAKE_CURRENT_SOURCE_DIR}/../design/tokens.json" "${CMAKE_CURRENT_SOURCE_DIR}/../design/emoji.json")

target_include_directories(fenestra-shell PRIVATE src/core src/services ${CMAKE_CURRENT_BINARY_DIR})
target_compile_definitions(fenestra-shell PRIVATE FENESTRA_SHELL_VERSION="${PROJECT_VERSION}")

target_link_libraries(fenestra-shell PRIVATE
    Qt6::Core Qt6::Gui Qt6::Quick Qt6::DBus Qt6::WaylandClient Qt6::WaylandClientPrivate
    LayerShellQt::Interface Wayland::Client
    KF6::Service KF6::KIOGui KF6::KIOCore KF6::WindowSystem KF6::NetworkManagerQt KF6::PulseAudioQt KF6::GlobalAccel KF6::ConfigCore KF6::IdleTime
    PolkitQt6-1::Agent PkgConfig::GWEATHER PkgConfig::PIPEWIRE)

install(TARGETS fenestra-shell RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
# The performance-mode key and the CPU's temperature ceiling (system service, ../hotkeys).
add_executable(fenestra-performance-key ../hotkeys/fenestra-performance-key.cpp ../hotkeys/modelogic.h)
set_target_properties(fenestra-performance-key PROPERTIES AUTOMOC OFF)
install(TARGETS fenestra-performance-key RUNTIME DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/fenestra)
install(FILES data/org.fenestra.Shell.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)

# The session itself (GDM entry, launcher, systemd user units, crash notice): ../session.
option(FENESTRA_INSTALL_SESSION "Install the Fenestra session files from ../session" ON)
if(FENESTRA_INSTALL_SESSION)
    set(session_dir ${CMAKE_CURRENT_SOURCE_DIR}/../session)
    install(FILES ${session_dir}/wayland-sessions/fenestra.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/wayland-sessions)
    install(PROGRAMS ${session_dir}/libexec/fenestra-session ${session_dir}/libexec/fenestra-session-inner
                     ${session_dir}/libexec/fenestra-shell-crashlog ${session_dir}/libexec/fenestra-shell-failed
                     ${session_dir}/libexec/fenestra-boot-check ${session_dir}/libexec/fenestra-sleep-log
                     ${session_dir}/libexec/fenestra-portal-login ${session_dir}/libexec/fenestra-face-server
                     ${session_dir}/libexec/fenestra-clock-keeper ${session_dir}/libexec/fenestra-electron-keyring
                     ${session_dir}/../desktop/printing/fenestra-printer-driver
            DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/fenestra)
    install(FILES ${session_dir}/system/fenestra-clock-keeper.service ${session_dir}/system/fenestra-clock-save.service
                  ${session_dir}/system/fenestra-clock-save.timer
                  ${session_dir}/system/fenestra-performance-key.service
                  ${session_dir}/system/fenestra-printer-driver.service ${session_dir}/system/fenestra-printer-driver.path
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/system)
    install(FILES ${session_dir}/system/chronyd.service.d/fenestra.conf
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/system/chronyd.service.d)
    install(FILES ${session_dir}/system/tuned.service.d/fenestra.conf
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/system/tuned.service.d)
    install(FILES ${session_dir}/system/tuned.service.d/fenestra.conf
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/system/tuned-ppd.service.d)
    install(FILES ${session_dir}/chrony/chrony.conf DESTINATION ${CMAKE_INSTALL_DATADIR}/fenestra)
    install(FILES ${session_dir}/systemd/fenestra-session.target ${session_dir}/systemd/fenestra-shell.service
                  ${session_dir}/systemd/fenestra-hotkey-banner.service
                  ${session_dir}/systemd/fenestra-boot-check.service ${session_dir}/systemd/fenestra-sleep-log.service ${session_dir}/systemd/fenestra-print-resume.service
                  ${session_dir}/systemd/fenestra-face.service
                  ${session_dir}/systemd/fenestra-shell-failed.service ${session_dir}/systemd/fenestra-release-upgrade-user.service ${session_dir}/systemd/fenestra-oobe-first-login.service
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/user)
    install(FILES ${session_dir}/systemd/plasma-xdg-desktop-portal-kde.service.d/fenestra.conf
            DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/systemd/user/plasma-xdg-desktop-portal-kde.service.d)
    install(FILES ${session_dir}/portals/fenestra-portals.conf DESTINATION ${CMAKE_INSTALL_DATADIR}/xdg-desktop-portal)
endif()

# «Migrar a KDE» (fenestra-migrate + its polkit action) belongs to the GNOME-side overlay
# (build/build-overlay.sh, installed by Fenestra Update): it must exist before this package does,
# and `dnf remove fenestra-shell` (its rollback) must not remove it. OFF for the RPM.
option(FENESTRA_INSTALL_MIGRATOR "Install migrator/ (only for setups without the Fenestra overlay)" OFF)
if(FENESTRA_INSTALL_MIGRATOR)
    install(PROGRAMS ${CMAKE_CURRENT_SOURCE_DIR}/../migrator/fenestra-migrate DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/fenestra)
    install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/../migrator/org.fenestra.migrate.policy DESTINATION ${CMAKE_INSTALL_DATADIR}/polkit-1/actions)
endif()

# KWin parts: Fenestra decoration (Aurorae SVG themes), Alt+Tab switcher and window motion (../kwin).
# Privacy: firmware recording block switchable by the user; face set-up with the user's own password.
install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/../desktop/privacy/70-fenestra-recording-block.rules DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/udev/rules.d)
install(PROGRAMS ${CMAKE_CURRENT_SOURCE_DIR}/../packaging/privacy/fenestra-hello-enroll DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/fenestra)
install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/../desktop/privacy/org.fenestra.hello.policy DESTINATION ${CMAKE_INSTALL_DATADIR}/polkit-1/actions)
install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/../desktop/privacy/50-fenestra-enroll.rules DESTINATION ${CMAKE_INSTALL_DATADIR}/polkit-1/rules.d)
# Power on battery (any laptop): tuned profile that tuned-ppd uses for "Balanced" unplugged.
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../desktop/power/tuned/fenestra-battery DESTINATION ${CMAKE_INSTALL_PREFIX}/lib/tuned/profiles)
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../kwin/aurorae/ DESTINATION ${CMAKE_INSTALL_DATADIR}/aurorae/themes)
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../kwin/tabbox/ DESTINATION ${CMAKE_INSTALL_DATADIR}/kwin/tabbox)
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../kwin/outline/ DESTINATION ${CMAKE_INSTALL_DATADIR}/kwin/outline)
# App window open/close/minimize/maximize motion as Windows 11 (KWin scripted effect).
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../kwin/effects/ DESTINATION ${CMAKE_INSTALL_DATADIR}/kwin/effects)
# Windows 11 window corners drawn by the compositor (KWin C++ effect plugin; needs kwin-devel and
# is only loaded by the exact KWin version it was built against).
option(FENESTRA_BUILD_KWIN_PLUGINS "Build the KWin effect plugins in ../kwin/plugins (needs kwin-devel)" ON)
if(FENESTRA_BUILD_KWIN_PLUGINS)
    # Without kwin-devel (and the libepoxy/libdrm headers its CMake config looks up) the shell
    # still builds; the RPM lists the plugin, so a package build without it fails.
    find_package(Qt6 QUIET COMPONENTS Widgets)
    find_package(KWin QUIET)
    if(KWin_FOUND AND TARGET Qt6::Widgets)
        add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../kwin/plugins/fenestra-corners ${CMAKE_CURRENT_BINARY_DIR}/fenestra-corners)
    else()
        message(WARNING "kwin-devel (with libepoxy-devel, libdrm-devel) not found: fenestra-corners is not built")
    endif()
endif()
# Look-and-feel package (kdeglobals defaults) and the lock screen: Plasma 6's kscreenlocker takes
# it from the shell package named in plasmashellrc [Shell] ShellPackage (KWinIntegration sets it).
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../lnf/org.fenestra.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/plasma/look-and-feel)
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../shells/org.fenestra.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/plasma/shells)
