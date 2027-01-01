#include "StalkerAttackTiming.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>

namespace
{
    int CasesRun = 0;

    void ExpectNear(const char* name, float actual, float expected)
    {
        ++CasesRun;
        if (!std::isfinite(actual) || std::fabs(actual - expected) > 0.00001f)
        {
            std::cerr << name << ": expected " << expected
                      << ", got " << actual << '\n';
            std::exit(EXIT_FAILURE);
        }
    }

    void ExpectBeforeStateEnd(const char* name, float montageLength)
    {
        ++CasesRun;
        const LastSignal::StalkerAttackTiming timing =
            LastSignal::CalculateStalkerAttackTiming(montageLength, true);
        if (!(timing.ImpactDelaySeconds < timing.StateDurationSeconds))
        {
            std::cerr << name << ": impact " << timing.ImpactDelaySeconds
                      << " must precede state end " << timing.StateDurationSeconds
                      << '\n';
            std::exit(EXIT_FAILURE);
        }
    }
}

int main()
{
    using LastSignal::CalculateStalkerAttackTiming;

    const auto noMontage = CalculateStalkerAttackTiming(12.0f, false);
    ExpectNear("no montage uses default impact delay", noMontage.ImpactDelaySeconds, 0.3f);
    ExpectNear("no montage uses default state duration", noMontage.StateDurationSeconds, 0.45f);

    const auto zeroLength = CalculateStalkerAttackTiming(0.0f, true);
    ExpectNear("zero-length montage clamps impact delay", zeroLength.ImpactDelaySeconds, 0.2f);
    ExpectNear("zero-length montage clamps state duration", zeroLength.StateDurationSeconds, 0.25f);

    const auto shortMontage = CalculateStalkerAttackTiming(0.1f, true);
    ExpectNear("short montage clamps impact delay", shortMontage.ImpactDelaySeconds, 0.2f);
    ExpectNear("short montage clamps state duration", shortMontage.StateDurationSeconds, 0.25f);

    const auto ordinaryMontage = CalculateStalkerAttackTiming(1.0f, true);
    ExpectNear("ordinary montage scales impact delay", ordinaryMontage.ImpactDelaySeconds, 0.35f);
    ExpectNear("ordinary montage preserves state duration", ordinaryMontage.StateDurationSeconds, 1.0f);

    const auto longMontage = CalculateStalkerAttackTiming(2.0f, true);
    ExpectNear("long montage caps impact delay", longMontage.ImpactDelaySeconds, 0.6f);
    ExpectNear("long montage preserves state duration", longMontage.StateDurationSeconds, 2.0f);

    const auto negativeLength = CalculateStalkerAttackTiming(-1.0f, true);
    ExpectNear("negative montage length uses default impact delay", negativeLength.ImpactDelaySeconds, 0.3f);
    ExpectNear("negative montage length uses default state duration", negativeLength.StateDurationSeconds, 0.45f);

    const auto nanLength = CalculateStalkerAttackTiming(std::numeric_limits<float>::quiet_NaN(), true);
    ExpectNear("NaN montage length uses default impact delay", nanLength.ImpactDelaySeconds, 0.3f);
    ExpectNear("NaN montage length uses default state duration", nanLength.StateDurationSeconds, 0.45f);

    const auto infiniteLength = CalculateStalkerAttackTiming(std::numeric_limits<float>::infinity(), true);
    ExpectNear("infinite montage length uses default impact delay", infiniteLength.ImpactDelaySeconds, 0.3f);
    ExpectNear("infinite montage length uses default state duration", infiniteLength.StateDurationSeconds, 0.45f);

    ExpectBeforeStateEnd("zero-length impact precedes state end", 0.0f);
    ExpectBeforeStateEnd("short impact precedes state end", 0.1f);
    ExpectBeforeStateEnd("minimum-state boundary keeps impact first", 0.25f);
    ExpectBeforeStateEnd("ordinary impact precedes state end", 1.0f);
    ExpectBeforeStateEnd("long impact precedes state end", 3.0f);

    std::cout << "Stalker attack timing: " << CasesRun << " cases passed\n";
    return EXIT_SUCCESS;
}
