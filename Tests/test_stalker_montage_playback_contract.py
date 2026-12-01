import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Source/TheLastSignal/Private/SignalStalker.cpp"


class StalkerMontagePlaybackContractTests(unittest.TestCase):
    def test_attack_timing_uses_only_a_successfully_started_montage(self):
        source = SOURCE.read_text(encoding="utf-8")
        attack = source.split("void ASignalStalker::PerformAttack()", 1)[1].split(
            "\\nvoid ASignalStalker::ApplyAttackDamage()", 1
        )[0]

        self.assertIn("float PlayedMontageLengthSeconds = 0.0f;", attack)
        self.assertIn(
            "PlayedMontageLengthSeconds = AnimInstance->Montage_Play(AttackMontage);",
            attack,
        )
        self.assertIn(
            "const bool bMontageStarted = PlayedMontageLengthSeconds > 0.0f;",
            attack,
        )
        self.assertIn(
            "PlayedMontageLengthSeconds,\\n            bMontageStarted",
            attack,
        )
        self.assertNotIn("AttackMontage->GetPlayLength()", attack)
        self.assertNotIn("AttackMontage != nullptr", attack)

    def test_missing_mesh_or_anim_instance_keeps_safe_no_montage_defaults(self):
        source = SOURCE.read_text(encoding="utf-8")
        attack = source.split("void ASignalStalker::PerformAttack()", 1)[1].split(
            "\\nvoid ASignalStalker::ApplyAttackDamage()", 1
        )[0]

        self.assertIn("float PlayedMontageLengthSeconds = 0.0f;", attack)
        self.assertIn("if (USkeletalMeshComponent* CharacterMesh = GetMesh())", attack)
        self.assertIn("if (UAnimInstance* AnimInstance = CharacterMesh->GetAnimInstance())", attack)
        self.assertIn("const bool bMontageStarted = PlayedMontageLengthSeconds > 0.0f;", attack)


if __name__ == "__main__":
    unittest.main()
