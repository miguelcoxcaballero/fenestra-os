// SPDX-License-Identifier: GPL-3.0-or-later
// CPU priority for this process's own threads through RealtimeKit (what PipeWire uses; no root).
// Only the threads that receive events and draw: helpers and the apps the shell starts keep the
// normal priority (rtkit sets SCHED_RESET_ON_FORK).
#pragma once

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCall>
#include <QDir>
#include <QFile>

#include <sched.h>
#include <sys/resource.h>

namespace Priority
{
inline void raise(int nice)
{
    static const QList<QByteArray> kThreads{"fenestra-shell", "WaylandEventThr", "QSGRenderThread", "QDBusConnection"};
    const QDir tasks(QStringLiteral("/proc/self/task"));
    for (const QString &t : tasks.entryList(QDir::Dirs | QDir::NoDotAndDotDot)) {
        QFile f(tasks.filePath(t + QStringLiteral("/comm")));
        if (!f.open(QIODevice::ReadOnly) || !kThreads.contains(f.readAll().trimmed()))
            continue;
        const int tid = t.toInt();
        if (getpriority(PRIO_PROCESS, id_t(tid)) <= nice)
            continue;
        QDBusMessage m = QDBusMessage::createMethodCall(QStringLiteral("org.freedesktop.RealtimeKit1"), QStringLiteral("/org/freedesktop/RealtimeKit1"),
                                                        QStringLiteral("org.freedesktop.RealtimeKit1"), QStringLiteral("MakeThreadHighPriority"));
        m << quint64(tid) << nice;
        QDBusConnection::systemBus().asyncCall(m);
    }
}
}
