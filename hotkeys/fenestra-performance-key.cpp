// SPDX-License-Identifier: GPL-3.0-or-later
// fenestra-performance-key: the laptop's performance-mode key (Fn+F11 on Samsung Galaxy Books), and
// the processor's temperature ceiling. A system service with real-time priority and its memory
// locked, so the key answers when the PC is overloaded and swapping:
//   - the kernel driver changes the platform profile; this notices, settles the mode
//     (modelogic.h), lifts the power saver's CPU limits at once and tells the banner through
//     /run/fenestra-performance-key/mode ("<milliseconds> <profile>");
//   - tuned gets the rest (its whole profile) when the presses stop, in a child process: it is
//     Python and may take seconds on a busy PC. tuned-ppd's own key watching is turned off
//     (sysfs_acpi_monitor=false): it applied each press late, over the next one;
//   - Intel: the temperature at which the CPU slows itself down (TCC offset) is kept at 88 °C or
//     lower. Galaxy Books come at 94 °C and stay there under any long load.
#include "modelogic.h"

#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <fcntl.h>
#include <glob.h>
#include <poll.h>
#include <sched.h>
#include <signal.h>
#include <string>
#include <sys/inotify.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

namespace
{
const char kProfile[] = "/sys/firmware/acpi/platform_profile";
const char kState[] = "/run/fenestra-performance-key/mode";
const char kNoTurbo[] = "/sys/devices/system/cpu/intel_pstate/no_turbo";
const int kMaxCelsius = 88;
const long kSettleMs = 500;       // presses closer than this are one choice for tuned
const long kThermalMs = 30000;    // the firmware may put its own limit back (resume, charger)

long now()
{
    timespec t;
    clock_gettime(CLOCK_BOOTTIME, &t);
    return t.tv_sec * 1000L + t.tv_nsec / 1000000;
}
std::string readText(const char *path)
{
    char buf[128];
    const int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return {};
    const ssize_t n = read(fd, buf, sizeof buf);
    close(fd);
    std::string s(buf, n > 0 ? size_t(n) : 0);
    while (!s.empty() && (s.back() == '\n' || s.back() == ' ')) s.pop_back();
    return s;
}
bool writeText(const char *path, const std::string &text)
{
    const int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) return false;
    const bool ok = write(fd, text.data(), text.size()) == ssize_t(text.size());
    close(fd);
    return ok;
}
std::string firstMatch(const char *pattern)
{
    glob_t g{};
    std::string s;
    if (glob(pattern, 0, nullptr, &g) == 0 && g.gl_pathc) s = g.gl_pathv[0];
    globfree(&g);
    return s;
}

void publish(const std::string &mode)
{
    // One short write in place: readers wait for the close.
    const int fd = open(kState, O_WRONLY | O_CREAT | O_CLOEXEC, 0644);
    if (fd < 0) return;
    char line[64];
    const int n = snprintf(line, sizeof line, "%-15ld %-30s\n", now(), mode.c_str());
    if (pwrite(fd, line, size_t(n), 0) != n) perror("fenestra-performance-key: mode");
    close(fd);
}

// Leaving Silent: full speed now, not when tuned gets to it.
void liftCpu(const std::string &mode)
{
    if (mode != "balanced" && mode != "performance") return;
    if (readText(kNoTurbo) == "1") writeText(kNoTurbo, "0");
    glob_t g{};
    if (glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/energy_performance_preference", 0, nullptr, &g) == 0)
        for (size_t i = 0; i < g.gl_pathc; ++i)
            writeText(g.gl_pathv[i], mode == "performance" ? "performance" : "balance_performance");
    globfree(&g);
}

class Thermal
{
public:
    Thermal()
    {
        m_offset = firstMatch("/sys/devices/pci0000:00/*/tcc_offset_degree_celsius");
        // TjMax in m°C, as coretemp reports it.
        const std::string crit = firstMatch("/sys/devices/platform/coretemp.0/hwmon/hwmon*/temp1_crit");
        if (!crit.empty()) m_tjMax = atoi(readText(crit.c_str()).c_str()) / 1000;
    }
    void enforce()
    {
        if (m_offset.empty() || m_tjMax < 95 || m_tjMax > 125) return;
        const int want = m_tjMax - kMaxCelsius, have = atoi(readText(m_offset.c_str()).c_str());
        if (have >= want) return;       // already as cool or cooler
        const bool ok = writeText(m_offset.c_str(), std::to_string(want));
        if (ok != m_ok || !m_told)
            fprintf(stderr, ok ? "CPU limit: %d °C (was %d)\n" : "CPU limit: %d °C refused by the firmware (stays at %d)\n",
                    kMaxCelsius, m_tjMax - have);
        m_ok = ok; m_told = true;
    }
private:
    std::string m_offset;
    int m_tjMax = 0;
    bool m_ok = true, m_told = false;
};

pid_t startTuned(const char *powerProfile)
{
    const pid_t pid = fork();
    if (pid) return pid;
    // Not real-time: only the key itself is.
    sched_param p{};
    sched_setscheduler(0, SCHED_OTHER, &p);
    sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, nullptr);
    execl("/usr/bin/busctl", "busctl", "--system", "--timeout=60", "set-property", "net.hadess.PowerProfiles",
          "/net/hadess/PowerProfiles", "net.hadess.PowerProfiles", "ActiveProfile", "s", powerProfile, nullptr);
    _exit(127);
}
void onChild(int) {}   // only to interrupt poll
}

int main()
{
    Thermal thermal;
    thermal.enforce();

    const int fd = open(kProfile, O_RDONLY | O_CLOEXEC);
    const int ino = inotify_init1(IN_CLOEXEC | IN_NONBLOCK);
    if (fd >= 0) inotify_add_watch(ino, kProfile, IN_OPEN | IN_CLOSE_WRITE | IN_CLOSE_NOWRITE);
    auto profile = [fd] {
        char buf[64];
        const ssize_t n = pread(fd, buf, sizeof buf, 0);
        std::string s(buf, n > 0 ? size_t(n) : 0);
        while (!s.empty() && s.back() == '\n') s.pop_back();
        return s;
    };
    const bool samsung = readText(firstMatch("/sys/class/platform-profile/*/name").c_str()) == "samsung-galaxybook";
    std::string last = fd >= 0 ? profile() : std::string();
    ModeLogic logic(samsung, last);

    // A change with a writer (open … close) is tuned's; without one it is the driver's: the key.
    long writerOpen = 0, writerClosed = 0;
    auto drain = [&] {
        alignas(inotify_event) char buf[4096];
        ssize_t n;
        while ((n = read(ino, buf, sizeof buf)) > 0)
            for (char *p = buf; p < buf + n;) {
                const auto *e = reinterpret_cast<inotify_event *>(p);
                if (e->mask & IN_OPEN) writerOpen = now();
                if (e->mask & IN_CLOSE_WRITE) { writerClosed = now(); writerOpen = 0; }
                if (e->mask & IN_CLOSE_NOWRITE) writerOpen = 0;
                p += sizeof(inotify_event) + e->len;
            }
    };
    auto byWriter = [&] {
        const long t0 = now();
        for (;;) {
            drain();
            const long t = now();
            if (writerClosed && t - writerClosed < 60) return true;
            // The close follows the change at once; longer only if someone has the file open.
            if (t - t0 >= (writerOpen && t0 - writerOpen < 1000 ? 150 : 15)) return false;
            pollfd w{ino, POLLIN, 0};
            poll(&w, 1, 5);
        }
    };
    auto put = [&](const std::string &mode) {
        if (writeText(kProfile, mode)) last = mode;
        drain();
        writerOpen = writerClosed = 0;
    };

    struct sigaction sa{};
    sa.sa_handler = onChild;
    sigaction(SIGCHLD, &sa, nullptr);
    if (mlockall(MCL_CURRENT | MCL_FUTURE) != 0) perror("fenestra-performance-key: mlockall");

    pid_t child = 0;
    long applyAt = 0, thermalAt = now() + kThermalMs;
    for (;;) {
        const long t = now();
        long wait = thermalAt - t;
        if (applyAt && !child) wait = std::min(wait, applyAt - t);
        // A child that ends between the check and poll is caught within a second.
        if (child) wait = std::min(wait, 1000L);
        pollfd f{fd, POLLPRI, 0};     // fd -1 (no platform profile): only the temperature
        poll(&f, 1, int(std::max(0L, wait)));

        if (fd >= 0) {
            const std::string p = profile();
            if (!p.empty() && p != last) {
                const bool written = byWriter();
                last = p;
                if (written) {
                    logic.written(p, child || applyAt);
                } else {
                    const std::string mode = logic.keyPressed(p);
                    if (mode != p) put(mode);
                    publish(mode);
                    liftCpu(mode);
                    if (*ModeLogic::powerProfile(mode)) applyAt = now() + kSettleMs;
                    fprintf(stderr, "key: %s\n", mode.c_str());
                }
                drain();
            }
        }
        if (child && waitpid(child, nullptr, WNOHANG) == child) {
            child = 0;
            // tuned is done; what it left must be the mode chosen, also if it is an older one.
            if (!applyAt && fd >= 0 && profile() != logic.intent()) put(logic.intent());
        }
        if (applyAt && !child && now() >= applyAt) {
            applyAt = 0;
            child = startTuned(ModeLogic::powerProfile(logic.intent()));
            if (child < 0) child = 0;
        }
        if (now() >= thermalAt) {
            thermal.enforce();
            thermalAt = now() + kThermalMs;
        }
    }
}
