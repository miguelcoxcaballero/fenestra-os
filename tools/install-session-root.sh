#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# sudo tools/install-session-root.sh: the session files the Fenestra RPM installs, for a system
# running Fenestra from the repo: the session scripts (one sign-in screen: the session tells GDM
# its display is up, so GDM never opens its own over Fenestra's lock screen) and the shell's unit.
set -eu
[ "$(id -u)" = 0 ] || exec sudo bash "$(readlink -f "$0")" "$@"
R=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
for f in fenestra-session fenestra-session-inner; do
    [ -f /usr/libexec/fenestra/$f ] && [ ! -f /usr/libexec/fenestra/$f.fenestra-orig ] && cp -p /usr/libexec/fenestra/$f /usr/libexec/fenestra/$f.fenestra-orig
    install -Dm755 "$R/session/libexec/$f" /usr/libexec/fenestra/$f
done
for f in fenestra-boot-check fenestra-sleep-log fenestra-electron-keyring; do install -Dm755 "$R/session/libexec/$f" /usr/libexec/fenestra/$f; done
for u in fenestra-shell.service fenestra-hotkey-banner.service fenestra-electron-bus.service fenestra-boot-check.service fenestra-sleep-log.service fenestra-print-resume.service fenestra-session.target; do
    install -Dm644 "$R/session/systemd/$u" /usr/lib/systemd/user/$u
done
install -Dm644 "$R/session/systemd/plasma-xdg-desktop-portal-kde.service.d/fenestra.conf" \
    /usr/lib/systemd/user/plasma-xdg-desktop-portal-kde.service.d/fenestra.conf
# The Fenestra portal also answers ScreenCast (wireless displays without KDE's chooser).
install -Dm644 "$R/desktop/portal/fenestra.portal" /usr/share/xdg-desktop-portal/portals/fenestra.portal
# chrony corrects a wrong clock at once, not only right after it starts.
install -Dm644 "$R/session/chrony/chrony.conf" /usr/share/fenestra/chrony.conf
install -Dm644 "$R/session/system/chronyd.service.d/fenestra.conf" /usr/lib/systemd/system/chronyd.service.d/fenestra.conf
# Epson printers on Epson's own driver, now and whenever a printer is added.
install -Dm755 "$R/desktop/printing/fenestra-printer-driver" /usr/libexec/fenestra/fenestra-printer-driver
install -Dm644 "$R/session/system/fenestra-printer-driver.service" /usr/lib/systemd/system/fenestra-printer-driver.service
install -Dm644 "$R/session/system/fenestra-printer-driver.path" /usr/lib/systemd/system/fenestra-printer-driver.path
# The performance-mode key and the CPU's temperature limit (hotkeys/); built with the shell.
KEY=$R/hotkeys/fenestra-performance-key.cpp
if BIN=$(mktemp) && g++ -std=c++20 -O2 -o "$BIN" "$KEY"; then
    install -Dm755 "$BIN" /usr/libexec/fenestra/fenestra-performance-key
    install -Dm644 "$R/session/system/fenestra-performance-key.service" /usr/lib/systemd/system/fenestra-performance-key.service
    for d in tuned tuned-ppd; do install -Dm644 "$R/session/system/tuned.service.d/fenestra.conf" /usr/lib/systemd/system/$d.service.d/fenestra.conf; done
    restorecon -F /usr/libexec/fenestra/fenestra-performance-key 2>/dev/null || true
    # That service hands the key's mode to tuned; tuned-ppd's own watching applied it late.
    [ ! -f /etc/tuned/ppd.conf ] || sed -i 's/^sysfs_acpi_monitor=.*/sysfs_acpi_monitor=false/' /etc/tuned/ppd.conf
    systemctl daemon-reload
    systemctl try-restart tuned.service tuned-ppd.service
    systemctl enable fenestra-performance-key.service >/dev/null 2>&1
    systemctl restart fenestra-performance-key.service
fi
rm -f "$BIN"
# The clock keeper (system): the clock never starts weeks behind after a flat battery.
install -Dm755 "$R/session/libexec/fenestra-clock-keeper" /usr/libexec/fenestra/fenestra-clock-keeper
for u in fenestra-clock-keeper.service fenestra-clock-save.service fenestra-clock-save.timer; do
    install -Dm644 "$R/session/system/$u" /usr/lib/systemd/system/$u
done
systemctl daemon-reload
systemctl enable fenestra-clock-keeper.service fenestra-clock-save.service >/dev/null 2>&1
systemctl enable --now fenestra-clock-save.timer >/dev/null 2>&1
systemctl start fenestra-clock-keeper.service
systemctl enable --now fenestra-printer-driver.path >/dev/null 2>&1
/usr/libexec/fenestra/fenestra-printer-driver
restorecon -F /usr/libexec/fenestra/fenestra-printer-driver 2>/dev/null || true
systemctl try-restart chronyd.service   # restarting also steps a clock that is off now
/usr/libexec/fenestra/fenestra-clock-keeper save
restorecon -F /usr/share/fenestra/chrony.conf 2>/dev/null || true
restorecon -F /usr/libexec/fenestra/fenestra-clock-keeper 2>/dev/null || true
restorecon -F /usr/libexec/fenestra/fenestra-session /usr/libexec/fenestra/fenestra-session-inner /usr/libexec/fenestra/fenestra-boot-check 2>/dev/null || true
echo "Done. It applies from the next sign-in."
