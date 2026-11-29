# Stalker melee timing contract

## Timing policy

The pure C++ helper at Source/TheLastSignal/Public/StalkerAttackTiming.h owns the timing policy used by ASignalStalker::PerformAttack. It has no Unreal Engine dependency.

For an assigned montage with a finite, non-negative length L (seconds):

- Impact delay: clamp(0.35 × L, 0.20, 0.60) seconds.
- Active attack-state duration: max(0.25, L) seconds.

For no montage, or an invalid montage length (negative, NaN, or infinity), the helper uses:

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

The 21 cases cover no-montage defaults, zero/short/ordinary/long montage lengths, negative and non-finite lengths, and the impact-before-state-expiry invariant.

## Validation boundary

GitHub Actions compiles this helper as standalone C++17 with warnings-as-errors and UndefinedBehaviorSanitizer. This does not compile the Unreal module or prove timer scheduling, montage playback, animation synchronization, or dodge behavior in Unreal runtime. Those still require an Editor playtest with and without an assigned montage.
