// SPDX-License-Identifier: GPL-3.0-or-later
// What the performance-mode key does, without any I/O (tests/hotkeys/test-modelogic.cpp).
//
// Samsung's kernel driver walks its four firmware profiles on every press (low-power, quiet,
// balanced, performance); Windows on the same laptop has three modes: Silent, Optimised and High
// performance. tuned then follows with the CPU settings, and while it changes profile it puts back
// older platform profiles for a moment. So the mode the user chose ("intent") is kept here: a press
// moves it one step in Windows' order whatever the firmware shows at that instant, and what tuned
// writes meanwhile never counts as a press.
#pragma once

#include <string>

class ModeLogic
{
public:
    ModeLogic(bool threeModes, const std::string &current)
        : m_three(threeModes), m_intent(current) {}

    // The platform profile changed by the key. Returns the mode to be in (write it if it differs).
    std::string keyPressed(const std::string &kernelValue)
    {
        if (!m_three)
            m_intent = kernelValue;
        else if (m_intent == "balanced")
            m_intent = "performance";
        else if (m_intent == "performance")
            m_intent = "low-power";
        else
            m_intent = "balanced";
        return m_intent;
    }
    // Somebody wrote the profile (Quick settings through tuned, plugging in). Ignored while a
    // key press is still being applied.
    void written(const std::string &value, bool applying)
    {
        if (!applying)
            m_intent = value;
    }
    const std::string &intent() const { return m_intent; }

    // power-profiles-daemon's name; "" = none (tuned is left alone, as tuned-ppd does).
    static const char *powerProfile(const std::string &platform)
    {
        return platform == "low-power" ? "power-saver" : platform == "balanced" ? "balanced"
             : platform == "performance" ? "performance" : "";
    }

private:
    bool m_three;
    std::string m_intent;
};
