// SPDX-License-Identifier: GPL-3.0-or-later
// g++ -std=c++20 -Ihotkeys tests/hotkeys/test-modelogic.cpp -o /tmp/t && /tmp/t
#include "modelogic.h"
#include <cstdio>
static int bad = 0;
static void is(const std::string &a, const char *b, const char *what)
{
    if (a != b) { ++bad; printf("FAIL %s: %s, not %s\n", what, a.c_str(), b); }
}
int main()
{
    // The driver's order: low-power, quiet, balanced, performance.
    ModeLogic m(true, "balanced");
    is(m.keyPressed("performance"), "performance", "1st press");
    is(m.keyPressed("low-power"), "low-power", "2nd press");
    is(m.keyPressed("quiet"), "balanced", "3rd press skips quiet");
    is(m.keyPressed("performance"), "performance", "4th press");
    // tuned puts an older profile back while it applies the press: the next press still advances.
    m.written("balanced", true);
    is(m.intent(), "performance", "tuned's writes don't change the choice");
    is(m.keyPressed("performance"), "low-power", "press over a stale profile");
    // Quick settings.
    m.written("performance", false);
    is(m.keyPressed("low-power"), "low-power", "after Quick settings");
    ModeLogic q(true, "quiet");
    is(q.keyPressed("balanced"), "balanced", "from quiet");
    // Other makers' keys choose the profile themselves.
    ModeLogic o(false, "balanced");
    is(o.keyPressed("quiet"), "quiet", "other laptop");
    is(ModeLogic::powerProfile("low-power"), "power-saver", "power profile");
    is(ModeLogic::powerProfile("quiet"), "", "no power profile");
    puts(bad ? "FAILED" : "ok");
    return bad != 0;
}
