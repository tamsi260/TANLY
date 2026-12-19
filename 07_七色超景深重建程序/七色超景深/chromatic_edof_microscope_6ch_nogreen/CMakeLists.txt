cmake_minimum_required(VERSION 3.22)

project(ChromaticEdofMicroscope
    VERSION 3.0.0
    DESCRIPTION "Seven-Channel Chromatic Aberration EDOF Microscope Software"
    LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# ---------------------------------------------------------------------------
# Build Options
# ---------------------------------------------------------------------------
option(EDOF_BUILD_UI "Build Qt 6 desktop application" ON)
option(EDOF_BUILD_TESTS "Build automated unit and golden-benchmark tests" ON)
option(EDOF_ENABLE_ONNXRUNTIME "Enable ONNX Runtime inference engine (CoreML/CPU/DirectML)" OFF)
option(EDOF_ENABLE_TOUPCAM "Enable ToupTek GPM174M camera SDK backend" OFF)

# Compiler warnings & optimization flags
if(MSVC)
    add_compile_options(/W4 /utf-8 /permissive-)
else()
    add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# ---------------------------------------------------------------------------
# Core Library: edof_core (Zero mandatory external dependencies)
# ---------------------------------------------------------------------------
add_library(edof_core STATIC
    src/core/calibration.cpp
    src/core/raw_recorder.cpp
    src/hal/mock_hardware.cpp
    src/hal/toupcam_camera.cpp
    src/hal/serial_led_controller.cpp
    src/hal/acquisition_controller.cpp
    src/algo/preprocessor.cpp
    src/algo/classical_reconstructor.cpp
    src/algo/onnx_reconstructor.cpp
    src/algo/measurement.cpp
    src/app/pipeline_service.cpp
)

target_include_directories(edof_core
    PUBLIC
        $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
        $<INSTALL_INTERFACE:include>
)

# Optional: ONNX Runtime (CoreML EP on macOS ARM64, CPU/DirectML on Windows)
if(EDOF_ENABLE_ONNXRUNTIME)
    find_path(ONNXRUNTIME_INCLUDE_DIR onnxruntime_cxx_api.h
        HINTS "${ONNXRUNTIME_ROOT}/include" ENV ONNXRUNTIME_ROOT
    )
    find_library(ONNXRUNTIME_LIB onnxruntime
        HINTS "${ONNXRUNTIME_ROOT}/lib" ENV ONNXRUNTIME_ROOT
    )
    if(ONNXRUNTIME_INCLUDE_DIR AND ONNXRUNTIME_LIB)
        target_compile_definitions(edof_core PUBLIC EDOF_HAS_ONNXRUNTIME=1)
        target_include_directories(edof_core PUBLIC "${ONNXRUNTIME_INCLUDE_DIR}")
        target_link_libraries(edof_core PUBLIC "${ONNXRUNTIME_LIB}")
        if(APPLE)
            target_compile_definitions(edof_core PUBLIC EDOF_HAS_COREML_EP=1)
        endif()
        message(STATUS "ONNX Runtime enabled: ${ONNXRUNTIME_LIB}")
    else()
        message(WARNING "EDOF_ENABLE_ONNXRUNTIME=ON but onnxruntime was not found. Falling back to stub.")
    endif()
endif()

# Optional: ToupTek GPM174M SDK (libtoupcam.dylib / toupcam.lib)
if(EDOF_ENABLE_TOUPCAM)
    find_path(TOUPCAM_INCLUDE_DIR toupcam.h
        HINTS "${TOUPCAM_ROOT}/inc" "${TOUPCAM_ROOT}/include" ENV TOUPCAM_ROOT
    )
    find_library(TOUPCAM_LIB toupcam
        HINTS "${TOUPCAM_ROOT}/win/x64" "${TOUPCAM_ROOT}/mac" "${TOUPCAM_ROOT}/lib" ENV TOUPCAM_ROOT
    )
    if(TOUPCAM_INCLUDE_DIR AND TOUPCAM_LIB)
        target_compile_definitions(edof_core PUBLIC EDOF_HAS_TOUPCAM=1)
        target_include_directories(edof_core PUBLIC "${TOUPCAM_INCLUDE_DIR}")
        target_link_libraries(edof_core PUBLIC "${TOUPCAM_LIB}")
        message(STATUS "ToupCam SDK enabled: ${TOUPCAM_LIB}")
    else()
        message(WARNING "EDOF_ENABLE_TOUPCAM=ON but ToupCam SDK was not found. Falling back to stub.")
    endif()
endif()

# ---------------------------------------------------------------------------
# Qt 6 Desktop Application
# ---------------------------------------------------------------------------
if(EDOF_BUILD_UI)
    find_package(Qt6 COMPONENTS Widgets QUIET)
    if(Qt6_FOUND)
        set(CMAKE_AUTOMOC ON)
        set(CMAKE_AUTORCC ON)
        set(CMAKE_AUTOUIC ON)

        add_executable(chromatic_edof_app
            src/ui/main.cpp
            src/ui/main_window.cpp
            src/ui/main_window.hpp
            src/ui/interactive_widgets.cpp
            src/ui/interactive_widgets.hpp
        )
        target_link_libraries(chromatic_edof_app PRIVATE edof_core Qt6::Widgets)
        if(APPLE)
            set_target_properties(chromatic_edof_app PROPERTIES MACOSX_BUNDLE TRUE)
        elseif(WIN32)
            set_target_properties(chromatic_edof_app PROPERTIES WIN32_EXECUTABLE TRUE)
        endif()
        message(STATUS "Qt6 found (${Qt6_VERSION}): building chromatic_edof_app")
    else()
        message(STATUS "Qt6 not found in CMAKE_PREFIX_PATH; skipping chromatic_edof_app. "
                       "Pass -DCMAKE_PREFIX_PATH=C:/Qt/6.8.3/msvc2022_64 to enable UI.")
    endif()
endif()

# ---------------------------------------------------------------------------
# Automated Tests & Golden Benchmark
# ---------------------------------------------------------------------------
if(EDOF_BUILD_TESTS)
    enable_testing()
    add_executable(edof_tests tests/test_pipeline.cpp)
    target_link_libraries(edof_tests PRIVATE edof_core)
    add_test(NAME edof_pipeline_tests COMMAND edof_tests)
endif()
