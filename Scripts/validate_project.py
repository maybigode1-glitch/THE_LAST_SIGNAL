#!/usr/bin/env python3
"""Repository-level checks for THE LAST SIGNAL; does not compile Unreal Engine."""
from __future__ import annotations
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = (
    "THE_LAST_SIGNAL.uproject", "Config/DefaultEngine.ini", "Config/DefaultInput.ini",
    "Scripts/create_relay_station_map.py", "Scripts/qa_relay_station.py",
    "Scripts/validate_unreal_environment.py", "Tests/test_unreal_environment.py", "Docs/UNREAL_54_BUILD.md",
    "Source/TheLastSignal/TheLastSignal.Build.cs", "Source/TheLastSignal/Private/TheLastSignal.cpp",
    "Source/TheLastSignal/Public/LastSignalCharacter.h", "Source/TheLastSignal/Private/LastSignalCharacter.cpp",
    "Source/TheLastSignal/Public/BatteryInventoryMath.h", "Source/TheLastSignal/Public/SurvivalHealthMath.h",
    "Source/TheLastSignal/Public/FlashlightBatteryMath.h",
    "Source/TheLastSignal/Public/ObjectiveProgressMath.h",
    "Source/TheLastSignal/Public/SignalInteractionRules.h",
    "Source/TheLastSignal/Public/StalkerTargetRules.h",
    "Source/TheLastSignal/Public/StalkerAttackTiming.h",
    "Tests/test_flashlight_battery_math.cpp",
    "Tests/test_objective_progress_math.cpp",
    "Tests/test_signal_interaction_rules.cpp",
    "Tests/test_stalker_target_rules.cpp",
    "Tests/test_stalker_attack_timing.cpp",
    "Source/TheLastSignal/Public/SignalInteractable.h", "Source/TheLastSignal/Private/SignalInteractable.cpp",
    "Source/TheLastSignal/Private/SignalInteractable.cpp",
    "Source/TheLastSignal/Public/SignalBatteryPickup.h", "Source/TheLastSignal/Private/SignalBatteryPickup.cpp",
    "Source/TheLastSignal/Public/LastSignalGameMode.h", "Source/TheLastSignal/Private/LastSignalGameMode.cpp",
    "Source/TheLastSignal/Public/LastSignalHUD.h", "Source/TheLastSignal/Private/LastSignalHUD.cpp",
    "Source/TheLastSignal/Public/SignalStalker.h", "Source/TheLastSignal/Private/SignalStalker.cpp",
    "Source/TheLastSignal/Public/SignalStalkerAnimInstance.h", "Source/TheLastSignal/Private/SignalStalkerAnimInstance.cpp",
    "Source/TheLastSignal/Public/SignalPrototypeArea.h", "Source/TheLastSignal/Private/SignalPrototypeArea.cpp",
    "Docs/FIRST_PLAYABLE_AREA.md",
    "Tests/test_survival_health_math.cpp",
)
def validate_uproject(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Invalid .uproject JSON: {exc}"]
    if not isinstance(data, dict):
        return [".uproject root must be a JSON object"]
    errors: list[str] = []
    association = data.get("EngineAssociation")
    # bool is a subclass of int in Python, but is never a valid UE association.
    if type(association) not in (str, int) or (isinstance(association, str) and not association.strip()):
        errors.append("EngineAssociation must be a non-empty string or number")
    modules = data.get("Modules")
    if not isinstance(modules, list) or not any(isinstance(m, dict) and m.get("Name") == "TheLastSignal" for m in modules):
        errors.append("Modules must declare the TheLastSignal runtime module")
    plugins = {p.get("Name"): p.get("Enabled") for p in data.get("Plugins", []) if isinstance(p, dict)}
    for plugin in ("PythonScriptPlugin", "EditorScriptingUtilities"):
        if plugins.get(plugin) is not True:
            errors.append(f"Required editor automation plugin not enabled: {plugin}")
    return errors
def validate_repository(root: Path) -> list[str]:
    errors: list[str] = []
    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            errors.append(f"Required project file missing: {relative}")
    project = root / "THE_LAST_SIGNAL.uproject"
    if project.is_file():
        errors.extend(validate_uproject(project))
    input_config = root / "Config/DefaultInput.ini"
    if input_config.is_file():
        config = input_config.read_text(encoding="utf-8")
        for mapping in ('ActionName="Flashlight",Key=F', 'ActionName="UseBattery",Key=R'):
            if mapping not in config:
                errors.append(f"Missing input mapping: {mapping}")
    checks = {
        "Source/TheLastSignal/Private/LastSignalCharacter.cpp": ("USpotLightComponent", "ToggleFlashlight", "FlashlightDrainPerSecond", "AddBatteryPack", "UseBatteryPack", '#include "SurvivalHealthMath.h"', "IsValidDamageAmount(DamageAmount)", "TryApplyDamageToHealth(", "DamageAfterEngineRules, UpdatedHealth, ActualDamage", "return ActualDamage;", '#include "FlashlightBatteryMath.h"', "ClampFlashlightBattery(FlashlightBattery)", "DrainFlashlightBattery(FlashlightBattery, FlashlightDrainPerSecond, DeltaSeconds)", "TryRechargeFlashlightBattery("),
        "Source/TheLastSignal/Private/SignalBatteryPickup.cpp": ("ASignalBatteryPickup", "AddBatteryPack", "Destroy()"),
        "Source/TheLastSignal/Private/LastSignalGameMode.cpp": ("RegisterSignalCollected", "AreObjectivesComplete", "LastSignal::TryRegisterSignalCollected", "GetRequiredSignals()", "ALastSignalHUD::StaticClass"),
        "Source/TheLastSignal/Public/LastSignalGameMode.h": ('#include "ObjectiveProgressMath.h"', "LastSignal::ClampSignalsCollected", "LastSignal::NormalizeRequiredSignals", "LastSignal::AreSignalObjectivesComplete"),
        "Source/TheLastSignal/Private/LastSignalHUD.cpp": ("GetFlashlightBatteryPercent", "GetBatteryPackCount", "GetSignalsCollected", "GetRequiredSignals", "DrawHUD", "FLASHLIGHT", "SPARE BATTERIES", "GetHealthPercent"),
        "Source/TheLastSignal/Private/SignalInteractable.cpp": ('#include "SignalInteractionRules.h"', "RegisterSignalCollected", "bHasBeenActivated", "Cast<ALastSignalCharacter>(InteractingActor)", "CanActivateSignalTerminal", "Character && !Character->IsDead()", "AreObjectivesComplete"),
        "Source/TheLastSignal/Private/SignalStalker.cpp": ("AAIController", "LineOfSightTo", "MoveToActor", "MoveToLocation", "PerformAttack", "TakeDamage", "GetRandomReachablePointInRadius", "FootstepSound", "AlertSound", "AttackSound", "SearchSound", "AmbientLoopSound", "ChaseLoopSound", "Montage_Play", "bIsAttacking", "ApplyAttackDamage", "AttackImpactTimer", '#include "StalkerMeleeRules.h"', '#include "StalkerTargetRules.h"', "CanUpdateStalkerBehaviour", '#include "StalkerAttackTiming.h"', "CalculateStalkerAttackTiming", "AttackTiming.ImpactDelaySeconds", "AttackTiming.StateDurationSeconds", "bHasLivingPlayer", "CanApplyStalkerMeleeDamage", "bHasAIController", "bHasLineOfSight", "GreyboxVisual", "BasicShapes/Cube.Cube"),
        "Source/TheLastSignal/Private/SignalStalkerAnimInstance.cpp": ("NativeUpdateAnimation", "GroundSpeed", "IsChasing", "IsSearching", "IsAttacking"),
        "Source/TheLastSignal/Private/SignalPrototypeArea.cpp": ("BuildGeometry", "SpawnObjectivesAndPickups", "SpawnStalker", "ASignalBatteryPickup", "ASignalInteractable", "ASignalStalker", "BasicShapes/Cube.Cube"),
    }
    for relative, tokens in checks.items():
        path = root / relative
        if path.is_file():
            source = path.read_text(encoding="utf-8")
            for token in tokens:
                if token not in source:
                    errors.append(f"{relative} missing expected element: {token}")
    automation = root / "Scripts/create_relay_station_map.py"
    if automation.is_file():
        source = automation.read_text(encoding="utf-8")
        for token in ("LVL_RelayStation01", "PlayerStart", "NavMeshBoundsVolume", "GameDefaultMap", "EditorStartupMap", "save_current_level", "RuntimeGeneration", "Dynamic", "SignalBatteryPickup", "SignalInteractable", "SignalStalker", "GENERATION_REPORT_NAME", "write_generation_report"):
            if token not in source:
                errors.append(f"Scripts/create_relay_station_map.py missing expected element: {token}")
    qa_script = root / "Scripts/qa_relay_station.py"
    if qa_script.is_file():
        source = qa_script.read_text(encoding="utf-8")
        for token in ("get_editor_world", "PlayerStart", "NavMeshBoundsVolume", "SignalInteractable", "SignalBatteryPickup", "SignalStalker", "RelayStation01_QA.json", "all(checks.values())"):
            if token not in source:
                errors.append(f"Scripts/qa_relay_station.py missing expected element: {token}")
    environment_script = root / "Scripts/validate_unreal_environment.py"
    if environment_script.is_file():
        source = environment_script.read_text(encoding="utf-8")
        for token in ("UE54_ROOT", "Engine/Build/Build.version", "EngineAssociation", "TheLastSignalEditor", "--build", "--build-and-qa", "UnrealEditor-Cmd.exe", "-ExecutePythonScript=", "run_editor_map_qa", "inspect_environment"):
            if token not in source:
                errors.append(f"Scripts/validate_unreal_environment.py missing expected element: {token}")
        try:
            compile(source, "validate_unreal_environment.py", "exec")
        except SyntaxError as exc:
            errors.append(f"Scripts/validate_unreal_environment.py has invalid syntax: {exc}")
    hud_path = root / "Source/TheLastSignal/Private/LastSignalHUD.cpp"
    if hud_path.is_file() and "\\n        const float HealthY" in hud_path.read_text(encoding="utf-8"):
        errors.append("LastSignalHUD.cpp contains literal escaped newlines in the health HUD block")
    return errors
def main() -> int:
    errors = validate_repository(ROOT)
    if errors:
        print("VALIDATION FAILED")
        for error in errors:
            print(f" - {error}")
        return 1
    print("VALIDATION PASSED: UE metadata, UE 5.4 workstation preflight, map creation and in-editor QA automation, first-area builder, objectives, pickups, HUD, enemy AI, animation/audio hooks, and input mappings.")
    print("Scope: static repository checks only; no Unreal build or runtime test was performed.")
    return 0
if __name__ == "__main__":
    sys.exit(main())
