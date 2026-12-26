cmake_minimum_required(VERSION 3.20)

project(TheLastSignalNativeRegressionTests LANGUAGES CXX)

include(CTest)
option(TLS_ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer for supported compilers" ON)

set(TLS_NATIVE_TEST_SOURCES
    test_battery_inventory.cpp
    test_stalker_melee_rules.cpp
    test_survival_health_math.cpp
    test_flashlight_battery_math.cpp
    test_objective_progress_math.cpp
    test_signal_interaction_rules.cpp
    test_stalker_target_rules.cpp
    test_stalker_attack_timing.cpp
)

set(TLS_PUBLIC_INCLUDE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../Source/TheLastSignal/Public")

foreach(test_source IN LISTS TLS_NATIVE_TEST_SOURCES)
    get_filename_component(test_name "${test_source}" NAME_WE)
    add_executable("${test_name}" "${CMAKE_CURRENT_SOURCE_DIR}/${test_source}")
    target_compile_features("${test_name}" PRIVATE cxx_std_17)
    target_include_directories("${test_name}" PRIVATE "${TLS_PUBLIC_INCLUDE_DIR}")

    if(MSVC)
        target_compile_options("${test_name}" PRIVATE /W4 /WX /permissive-)
    else()
        target_compile_options("${test_name}" PRIVATE -Wall -Wextra -Werror -pedantic)
    endif()

    if(TLS_ENABLE_UBSAN AND NOT MSVC AND CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options("${test_name}" PRIVATE -fsanitize=undefined -fno-sanitize-recover=undefined)
        target_link_options("${test_name}" PRIVATE -fsanitize=undefined -fno-sanitize-recover=undefined)
    endif()

    add_test(NAME "${test_name}" COMMAND "${test_name}")
endforeach()
