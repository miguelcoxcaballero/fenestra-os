#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Switching Bluetooth off ends what was under way (a pairing, a connection), against a mock BlueZ
on a private bus:  dbus-run-session -- python3 tests/test_bluetooth_switch.py"""
import os
import sys

os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = os.environ["DBUS_SESSION_BUS_ADDRESS"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gio, GLib  # noqa: E402

from fenestra_settings.backends import bluetooth  # noqa: E402

XML = """<node><interface name="org.freedesktop.DBus.ObjectManager">
<method name="GetManagedObjects"><arg type="a{oa{sa{sv}}}" direction="out"/></method></interface>
<interface name="org.bluez.Adapter1"><method name="StartDiscovery"/><method name="StopDiscovery"/></interface>
<interface name="org.bluez.AgentManager1"><method name="RegisterAgent"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="UnregisterAgent"><arg type="o" direction="in"/></method></interface>
<interface name="org.bluez.Device1"><method name="Pair"/><method name="CancelPairing"/><method name="Connect"/>
<property name="Address" type="s" access="read"/></interface></node>"""
ADAPTER, MOUSE = "/org/bluez/hci0", "/org/bluez/hci0/dev_AA"
powered, calls, waiting = True, [], []
bus = Gio.DBusConnection.new_for_address_sync(
    os.environ["DBUS_SESSION_BUS_ADDRESS"],
    Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)


def method(_c, _s, path, _i, name, _a, inv):
    calls.append(name)
    if name == "GetManagedObjects":
        inv.return_value(GLib.Variant("(a{oa{sa{sv}}})", ({
            ADAPTER: {"org.bluez.Adapter1": {"Powered": GLib.Variant("b", powered)}},
            MOUSE: {"org.bluez.Device1": {"Address": GLib.Variant("s", "AA"), "Name": GLib.Variant("s", "Mouse")}}},)))
    elif name == "Pair":
        waiting.append(inv)      # a mouse that never answers
    else:
        inv.return_value(None)


ifaces = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces}
for path, name in (("/", "org.freedesktop.DBus.ObjectManager"), ("/org/bluez", "org.bluez.AgentManager1"),
                   (ADAPTER, "org.bluez.Adapter1"), (MOUSE, "org.bluez.Device1")):
    bus.register_object(path, ifaces[name], method, lambda *_: GLib.Variant("s", "AA"), None)
Gio.bus_own_name_on_connection(bus, "org.bluez", Gio.BusNameOwnerFlags.NONE, None, None)


def block(blocked):              # the radio, as BlueZ reacts to rfkill
    global powered
    powered = not blocked
    bus.emit_signal(None, ADAPTER, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                    GLib.Variant("(sa{sv}as)", ("org.bluez.Adapter1", {"Powered": GLib.Variant("b", powered)}, [])))


bluetooth._block_radio = block
ctx = GLib.MainContext.default()


def until(cond, ms=4000):
    over = []
    t = GLib.timeout_add(ms, lambda: over.append(1) or False)
    while not cond() and not over:
        ctx.iteration(True)
    if not over:
        GLib.source_remove(t)
    return bool(cond())


news, results, states = [], [], []
bluetooth.watch(lambda: news.append(1))
until(lambda: False, 200)
dev = bluetooth.BtDevice(MOUSE, {"Address": "AA", "Name": "Mouse"})
bluetooth.pair(dev, lambda ok, _o, err: results.append((ok, err)))
assert until(lambda: waiting), "the pairing starts"
bluetooth.set_powered(ADAPTER, False, lambda ok, _r: states.append(ok))
assert until(lambda: results and states and news), "off: ends the pairing, answers and tells the page"
assert results == [(False, "cancelled")] and not bluetooth._pairings and not powered
assert until(lambda: "CancelPairing" in calls and "StopDiscovery" in calls and "UnregisterAgent" in calls)
waiting.pop().return_dbus_error("org.bluez.Error.AuthenticationCanceled", "x")
states.clear()
bluetooth.set_powered(ADAPTER, True, lambda ok, _r: states.append(ok))
assert until(lambda: states) and powered
n = calls.count("Pair") + calls.count("Connect")
until(lambda: False, 2500)
assert calls.count("Pair") + calls.count("Connect") == n == 1 and len(results) == 1, "on: nothing is tried again"
print("ok")
