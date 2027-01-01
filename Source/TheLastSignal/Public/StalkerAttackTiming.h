#pragma once

#include <algorithm>
#include <cmath>

namespace LastSignal
{
    struct StalkerAttackTiming
    {
        float ImpactDelaySeconds;
        float StateDurationSeconds;
    };

    // Keep the delayed melee impact inside the active attack state. Invalid
    // montage lengths use the same safe timing as an attack without a montage.
    inline StalkerAttackTiming CalculateStalkerAttackTiming(
        float montageLengthSeconds,
        bool hasMontage
    ) noexcept
    {
        constexpr float DefaultImpactDelaySeconds = 0.3f;
        constexpr float DefaultStateDurationSeconds = 0.45f;

        if (!hasMontage || !std::isfinite(montageLengthSeconds) ||
            montageLengthSeconds < 0.0f)
        {
            return {DefaultImpactDelaySeconds, DefaultStateDurationSeconds};
        }

        const float impactDelay = std::clamp(
            montageLengthSeconds * 0.35f, 0.2f, 0.6f
        );
        const float stateDuration = std::max(0.25f, montageLengthSeconds);
        return {impactDelay, stateDuration};
    }
}
