// Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
// SPDX-License-Identifier: MIT
// Loads a VST3 plugin the way a DAW does and runs audio through it offline.
//
//   plugin-host info <plugin.vst3>
//       JSON: name, vendor, reported latency, parameters (index, name, default, steps, label).
//   plugin-host render <plugin.vst3> <jobs.json>
//       Renders every job with one plugin instance, re-preparing when the rate or block changes:
//       {"jobs": [{"in": "a.f32", "out": "b.f32", "rate": 48000, "block": 256, "params": {"3": 0.5}}]}
//       Audio files are interleaved stereo float32. Prints one JSON line per job:
//       {"out": ..., "latency": samples, "seconds": processing time}.
#include <juce_audio_processors/juce_audio_processors.h>
#include <iostream>

namespace {

std::unique_ptr<juce::AudioPluginInstance> load(const juce::String& path, double rate, int block) {
    juce::VST3PluginFormat format;
    juce::OwnedArray<juce::PluginDescription> types;
    format.findAllTypesForFile(types, path);
    if (types.isEmpty()) {
        std::cerr << "no VST3 plugin in " << path << std::endl;
        return nullptr;
    }
    juce::String error;
    auto plugin = format.createInstanceFromDescription(*types[0], rate, block, error);
    if (!plugin) std::cerr << "could not load: " << error << std::endl;
    return plugin;
}

int info(const juce::String& path) {
    auto plugin = load(path, 48000, 256);
    if (!plugin) return 3;
    plugin->setPlayConfigDetails(2, 2, 48000, 256);
    plugin->prepareToPlay(48000, 256);
    auto* root = new juce::DynamicObject();
    root->setProperty("name", plugin->getName());
    root->setProperty("vendor", plugin->getPluginDescription().manufacturerName);
    root->setProperty("latency", plugin->getLatencySamples());
    root->setProperty("tail", plugin->getTailLengthSeconds());
    juce::Array<juce::var> params;
    for (auto* p : plugin->getParameters()) {
        auto* o = new juce::DynamicObject();
        o->setProperty("index", p->getParameterIndex());
        o->setProperty("name", p->getName(64));
        o->setProperty("default", p->getDefaultValue());
        o->setProperty("steps", p->getNumSteps());
        o->setProperty("discrete", p->isDiscrete());
        o->setProperty("label", p->getLabel());
        o->setProperty("automatable", p->isAutomatable());
        params.add(juce::var(o));
    }
    root->setProperty("parameters", params);
    std::cout << juce::JSON::toString(juce::var(root), true) << std::endl;
    plugin->releaseResources();
    return 0;
}

int render(const juce::String& path, const juce::String& jobsPath) {
    const auto jobs = juce::JSON::parse(juce::File(jobsPath).loadFileAsString())["jobs"];
    if (!jobs.isArray()) {
        std::cerr << "no jobs in " << jobsPath << std::endl;
        return 2;
    }
    auto plugin = load(path, 48000, 256);
    if (!plugin) return 3;
    auto& params = plugin->getParameters();
    juce::Array<float> defaults;
    for (auto* p : params) defaults.add(p->getDefaultValue());

    double preparedRate = 0;
    int preparedBlock = 0;
    for (const auto& job : *jobs.getArray()) {
        const double rate = job["rate"];
        const int block = job["block"];

        // Every job starts from the defaults, then applies its own values, as a DAW recalls a preset.
        for (int i = 0; i < params.size(); ++i) params[i]->setValueNotifyingHost(defaults[i]);
        if (auto* o = job["params"].getDynamicObject())
            for (const auto& kv : o->getProperties()) {
                const int i = kv.name.toString().getIntValue();
                if (i >= 0 && i < params.size()) params[i]->setValueNotifyingHost((float)(double)kv.value);
            }
        if (rate != preparedRate || block != preparedBlock) {
            if (preparedRate > 0) plugin->releaseResources();
            plugin->setPlayConfigDetails(2, 2, rate, block);
            plugin->prepareToPlay(rate, block);
            preparedRate = rate;
            preparedBlock = block;
        }
        plugin->reset();

        juce::MemoryBlock data;
        juce::File(job["in"].toString()).loadFileAsData(data);
        const int frames = (int)(data.getSize() / (2 * sizeof(float)));
        const auto* in = static_cast<const float*>(data.getData());
        std::vector<float> out((size_t)frames * 2);
        juce::AudioBuffer<float> buf(2, block);
        juce::MidiBuffer midi;

        const auto began = juce::Time::getHighResolutionTicks();
        for (int at = 0; at < frames; at += block) {
            const int n = std::min(block, frames - at);
            buf.setSize(2, n, false, false, true);
            for (int i = 0; i < n; ++i) {
                buf.setSample(0, i, in[(size_t)(at + i) * 2]);
                buf.setSample(1, i, in[(size_t)(at + i) * 2 + 1]);
            }
            midi.clear();
            plugin->processBlock(buf, midi);
            for (int i = 0; i < n; ++i) {
                out[(size_t)(at + i) * 2] = buf.getSample(0, i);
                out[(size_t)(at + i) * 2 + 1] = buf.getSample(1, i);
            }
        }
        const double seconds = juce::Time::highResolutionTicksToSeconds(juce::Time::getHighResolutionTicks() - began);

        juce::File(job["out"].toString()).replaceWithData(out.data(), out.size() * sizeof(float));
        auto* line = new juce::DynamicObject();
        line->setProperty("out", job["out"]);
        line->setProperty("latency", plugin->getLatencySamples());
        line->setProperty("seconds", seconds);
        std::cout << juce::JSON::toString(juce::var(line), true) << std::endl;
    }
    plugin->releaseResources();
    return 0;
}

} // namespace

int main(int argc, char** argv) {
    juce::ScopedJuceInitialiser_GUI juce;
    const juce::String mode = argc > 1 ? argv[1] : "";
    if (mode == "info" && argc == 3) return info(argv[2]);
    if (mode == "render" && argc == 4) return render(argv[2], argv[3]);
    std::cerr << "usage: plugin-host info <plugin.vst3>\n"
                 "       plugin-host render <plugin.vst3> <jobs.json>\n";
    return 2;
}
