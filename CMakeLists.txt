# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.22)
project(plugin_bench_host VERSION 1.0.0 LANGUAGES C CXX)

# The VST3 host the Python bench drives. Uses an existing JUCE checkout with
# -DFETCHCONTENT_SOURCE_DIR_JUCE=/path/to/JUCE, otherwise fetches JUCE 8.
include(FetchContent)
FetchContent_Declare(JUCE
    GIT_REPOSITORY https://github.com/juce-framework/JUCE.git
    GIT_TAG 8.0.9
    GIT_SHALLOW ON)
FetchContent_MakeAvailable(JUCE)

juce_add_console_app(plugin_host PRODUCT_NAME "plugin-host")
target_sources(plugin_host PRIVATE host/plugin_host.cpp)
target_compile_definitions(plugin_host PRIVATE
    JUCE_PLUGINHOST_VST3=1
    JUCE_WEB_BROWSER=0
    JUCE_USE_CURL=0)
target_link_libraries(plugin_host PRIVATE
    juce::juce_audio_processors
    juce::juce_recommended_config_flags
    juce::juce_recommended_warning_flags)
