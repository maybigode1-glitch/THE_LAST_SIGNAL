# Stalker melee timing contract

## Timing policy

The pure C++ helper at Source/TheLastSignal/Public/StalkerAttackTiming.h owns the timing policy used by ASignalStalker::PerformAttack. It has no Unreal Engine dependency.

Timing is based on the result of UAnimInstance::Montage_Play, not merely on whether an animation asset is assigned. Montage_Play returns the montage length in seconds and returns 0 when playback fails. The Stalker uses montage-based timing only when that return value is positive.

This avoids scheduling a long montage wind-up when the Stalker has no skeletal mesh, no AnimInstance, or cannot start the assigned montage. Those cases use the safe no-montage defaults below.

For a successfully started montage with a finite, non-negative returned length L (seconds):

- Impact delay: clamp(0.35 × L, 0.20, 0.60) seconds.
- Active attack-state duration: max(0.25, L) seconds.

For no montage, failed montage playback, or an invalid montage length (negative, NaN, or infinity), the helper uses:

- Impact delay: 0.30 seconds.
- Active attack-state duration: 0.45 seconds.

The selected bounds ensure that the scheduled impact precedes attack-state expiry for all valid non-negative montage lengths. The impact callback still independently revalidates the player, attack state, AI controller, range, and line of sight before applying damage.

## Standalone regression test

From the repository root:

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic \
      -fsanitize=undefined -fno-sanitize-recover=undefined \
      -I Source/TheLastSignal/Public \
      Tests/test_stalker_attack_timing.cpp \
      -o /tmp/test_stalker_attack_timing
    /tmp/test_stalker_attack_timing

The 21 C++ cases cover no-montage defaults, zero/short/ordinary/long montage lengths, negative and non-finite lengths, and the impact-before-state-expiry invariant. Two Python source-contract tests additionally verify that timing uses the successful Montage_Play result and that missing mesh/AnimInstance paths retain the no-montage fallback.

## Validation boundary

GitHub Actions compiles the timing helper as standalone C++17 with warnings-as-errors and UndefinedBehaviorSanitizer, and runs the Python source-contract suite. These checks do not compile the Unreal module or prove timer scheduling, actual montage playback, animation synchronization, or dodge behavior in Unreal runtime. Those still require an Editor playtest with and without a successfully assigned montage.
