# SPDX-License-Identifier: GPL-3.0-or-later
# Fenestra Shell and the Fenestra session (KWin). Build: packaging/build-rpm.sh
# build-rpm.sh passes the commit it builds: Release = <commit date>.git<short id> (ordered by
# date, so every newer Fenestra build is an upgrade), e.g. 0.1.0-20261106153000.gitc27400b.fc45.
%{!?fenestra_release: %global fenestra_release 1}
Name:           fenestra-shell
Version:        0.1.0
Release:        %{fenestra_release}%{?dist}
Summary:        Fenestra desktop shell and session for KWin
License:        GPL-3.0-or-later
URL:            https://github.com/miguelcoxcaballero/fenestra-os
Source0:        %{name}-%{version}.tar.gz
%{?fenestra_commit:VCS:            %{url}/commit/%{fenestra_commit}}

BuildRequires:  cmake ninja-build gcc-c++ extra-cmake-modules python3
BuildRequires:  qt6-qtbase-devel qt6-qtbase-private-devel qt6-qtdeclarative-devel qt6-qtwayland-devel
BuildRequires:  layer-shell-qt-devel plasma-wayland-protocols-devel wayland-devel
BuildRequires:  kf6-kservice-devel kf6-kio-devel kf6-kwindowsystem-devel kf6-networkmanager-qt-devel
BuildRequires:  kf6-bluez-qt-devel pulseaudio-qt-qt6-devel kf6-kglobalaccel-devel kf6-kconfig-devel kf6-kidletime-devel
BuildRequires:  polkit-qt6-1-devel libgweather-devel pipewire-devel
# KWin effect plugin (kwin/plugins/fenestra-corners): KWin's headers and what its CMake config needs.
BuildRequires:  kwin-devel libepoxy-devel libdrm-devel

# KWin only loads the corners plugin with the version it was built against (KWIN_PLUGIN_VERSION_STRING).
%global kwin_ver %(rpm -q --qf '%%{VERSION}' kwin-devel 2>/dev/null | grep -E '^[0-9]' || true)
%if "%{kwin_ver}" != ""
Requires:       kwin-libs%{?_isa} = %{kwin_ver}
%endif
Requires:       kwin xorg-x11-server-Xwayland layer-shell-qt qt6-qtsvg kscreenlocker kscreen
# Wi-Fi sign-in pages (session/libexec/fenestra-portal-login).
Requires:       webkitgtk6.0 python3-gobject NetworkManager-libnm
# Lock screen: its PAM services (kde, kde-fingerprint), Wi-Fi list, data engines, keyboard layouts, media.
Requires:       plasma-workspace plasma-nm plasma5support
Requires:       xdg-desktop-portal-kde xdg-desktop-portal-gtk kf6-bluez-qt pipewire-libs
# GNOME stays installed as the fallback session; nothing here replaces GDM.
Requires:       gdm
Requires:       xdg-dbus-proxy
# Power profiles: tuned-ppd provides power-profiles-daemon's D-Bus API (Quick settings, Energy saver).
Recommends:     tuned-ppd

%description
Fenestra Shell draws the Fenestra desktop (taskbar, Start, Search, quick settings,
notifications, calendar, desktop icons, lock screen) on top of KWin. The package adds the
"Fenestra" session to GDM next to GNOME, the Fenestra window decoration and Alt+Tab switcher.
«Migrar a KDE» (fenestra-migrate) is not in this package: the Fenestra overlay ships it, so
it is there before this package is installed and stays when it is removed.

%prep
%autosetup

%build
python3 tools/build-aurorae-theme.py
%cmake -S shell -G Ninja -DFENESTRA_INSTALL_MIGRATOR=OFF
%cmake_build

%install
%cmake_install
install -Dm755 packaging/lockscreen/fenestra-lock-hello %{buildroot}%{_libexecdir}/fenestra/fenestra-lock-hello
install -Dm755 packaging/lockscreen/fenestra-sign-in %{buildroot}%{_libexecdir}/fenestra/fenestra-sign-in
# Windows Hello for the lock screen: face + fingerprint in kscreenlocker's parallel worker only.
install -d %{buildroot}%{_libdir}/security
gcc %{optflags} -shared -fPIC -o %{buildroot}%{_libdir}/security/pam_fenestra_hello.so packaging/lockscreen/pam_fenestra_hello.c %{_libdir}/libpam.so.0

%post
# The clock never starts weeks behind after a flat battery (session/libexec/fenestra-clock-keeper).
systemctl enable fenestra-clock-keeper.service fenestra-clock-save.service fenestra-clock-save.timer >/dev/null 2>&1 || :
%{_libexecdir}/fenestra/fenestra-clock-keeper save >/dev/null 2>&1 || :
# Epson printers on Epson's own driver (desktop/printing/fenestra-printer-driver).
systemctl enable --now fenestra-printer-driver.path >/dev/null 2>&1 || :
%{_libexecdir}/fenestra/fenestra-printer-driver >/dev/null 2>&1 || :
# chrony reads Fenestra's chrony.conf (a wrong clock is stepped at once): session/chrony.
systemctl daemon-reload >/dev/null 2>&1 || :
systemctl try-restart chronyd.service >/dev/null 2>&1 || :
# On battery, tuned-ppd's "Balanced" becomes fenestra-battery (desktop/power/tuned): any laptop.
ppd=%{_sysconfdir}/tuned/ppd.conf
if [ -f "$ppd" ] && ! grep -q '^balanced=fenestra-battery' "$ppd"; then
    if grep -q '^\[battery\]' "$ppd"; then
        sed -i -E '/^\[battery\]/,/^\[/{s/^balanced=.*/balanced=fenestra-battery/}' "$ppd"
        grep -q '^balanced=fenestra-battery' "$ppd" || sed -i '/^\[battery\]/a balanced=fenestra-battery' "$ppd"
    else
        printf '\n[battery]\nbalanced=fenestra-battery\n' >> "$ppd"
    fi
    systemctl try-restart tuned-ppd.service >/dev/null 2>&1 || :
fi
# The performance-mode key (hotkeys/): it hands the mode to tuned, so tuned-ppd stops watching it.
if [ -f "$ppd" ]; then
    sed -i 's/^sysfs_acpi_monitor=.*/sysfs_acpi_monitor=false/' "$ppd"
    systemctl try-restart tuned.service tuned-ppd.service >/dev/null 2>&1 || :
fi
systemctl enable fenestra-performance-key.service >/dev/null 2>&1 || :
systemctl restart fenestra-performance-key.service >/dev/null 2>&1 || :
# Lock screen: face and fingerprint only in kscreenlocker's parallel worker (never the password's).
# Also undoes version 1, which had put pam_howdy.so in front of the password.
if [ -f %{_sysconfdir}/pam.d/kde-fingerprint ]; then
    %{_libexecdir}/fenestra/fenestra-lock-hello enable >/dev/null 2>&1 || :
fi

%preun
if [ "$1" -eq 0 ]; then
    systemctl disable --now fenestra-performance-key.service >/dev/null 2>&1 || :
    systemctl disable fenestra-clock-keeper.service fenestra-clock-save.service fenestra-clock-save.timer >/dev/null 2>&1 || :
fi

%postun
# Removed (not upgraded): give "Balanced" on battery back to tuned's own profile.
if [ "$1" -eq 0 ] && [ -f %{_sysconfdir}/tuned/ppd.conf ]; then
    sed -i 's/^sysfs_acpi_monitor=false$/sysfs_acpi_monitor=true/' %{_sysconfdir}/tuned/ppd.conf
    sed -i 's/^balanced=fenestra-battery$/balanced=balanced-battery/' %{_sysconfdir}/tuned/ppd.conf
    systemctl try-restart tuned-ppd.service >/dev/null 2>&1 || :
fi

%files
%license LICENSE
%{_bindir}/fenestra-shell
%{_libexecdir}/fenestra/fenestra-session
%{_libexecdir}/fenestra/fenestra-session-inner
%{_libexecdir}/fenestra/fenestra-shell-crashlog
%{_libexecdir}/fenestra/fenestra-shell-failed
%{_libexecdir}/fenestra/fenestra-boot-check
%{_libexecdir}/fenestra/fenestra-sleep-log
%{_libexecdir}/fenestra/fenestra-portal-login
%{_libexecdir}/fenestra/fenestra-face-server
%{_libexecdir}/fenestra/fenestra-clock-keeper
%{_libexecdir}/fenestra/fenestra-electron-keyring
%{_unitdir}/fenestra-clock-keeper.service
%{_unitdir}/fenestra-clock-save.service
%{_unitdir}/fenestra-clock-save.timer
%{_libexecdir}/fenestra/fenestra-performance-key
%{_unitdir}/fenestra-performance-key.service
%{_unitdir}/tuned.service.d/fenestra.conf
%{_unitdir}/tuned-ppd.service.d/fenestra.conf
%{_userunitdir}/fenestra-hotkey-banner.service
%{_userunitdir}/fenestra-electron-bus.service
%{_unitdir}/fenestra-printer-driver.service
%{_unitdir}/fenestra-printer-driver.path
%{_libexecdir}/fenestra/fenestra-printer-driver
%{_unitdir}/chronyd.service.d/fenestra.conf
%{_datadir}/fenestra/chrony.conf
%{_datadir}/wayland-sessions/fenestra.desktop
%{_datadir}/applications/org.fenestra.Shell.desktop
%{_userunitdir}/fenestra-session.target
%{_userunitdir}/fenestra-shell.service
%{_userunitdir}/fenestra-shell-failed.service
%{_userunitdir}/fenestra-boot-check.service
%{_userunitdir}/fenestra-sleep-log.service
%{_userunitdir}/fenestra-print-resume.service
%{_userunitdir}/fenestra-face.service
%{_userunitdir}/fenestra-release-upgrade-user.service
%{_userunitdir}/fenestra-oobe-first-login.service
%{_userunitdir}/plasma-xdg-desktop-portal-kde.service.d/fenestra.conf
%{_datadir}/aurorae/themes/Fenestra-Dark
%{_datadir}/aurorae/themes/Fenestra-Light
%{_datadir}/kwin/tabbox/fenestra
%{_datadir}/kwin/outline/fenestra
%{_datadir}/kwin/effects/fenestra-window-motion
%{_datadir}/kwin/effects/fenestra-unlock
%{_libdir}/qt6/plugins/kwin/effects/plugins/fenestra-corners.so
%{_datadir}/plasma/look-and-feel/org.fenestra.desktop
%{_datadir}/plasma/shells/org.fenestra.desktop
%{_libexecdir}/fenestra/fenestra-lock-hello
%{_libexecdir}/fenestra/fenestra-sign-in
%{_libdir}/security/pam_fenestra_hello.so
%{_datadir}/xdg-desktop-portal/fenestra-portals.conf
%{_prefix}/lib/tuned/profiles/fenestra-battery
%{_udevrulesdir}/70-fenestra-recording-block.rules
%{_libexecdir}/fenestra/fenestra-hello-enroll
%{_datadir}/polkit-1/actions/org.fenestra.hello.policy
%{_datadir}/polkit-1/rules.d/50-fenestra-enroll.rules


%changelog
* Fri Nov 06 2026 Fenestra <fenestra@users.noreply.github.com> - 0.1.0-1
- First package of the Fenestra session on KWin.
