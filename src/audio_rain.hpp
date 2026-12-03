// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/audio.hpp"
#include "poima/surface_wetness.hpp"

#include <algorithm>
#include <cmath>

namespace poima::audio_detail {
inline std::optional<AudioRainGainSample> sample_rain_gain(const AudioEmitter& emitter,
                                                           const wetness::State* weather,std::uint64_t tick) {
    if (!emitter.rain_gain) return {};
    const auto& rule=*emitter.rain_gain;
    const auto* recent=weather && weather->rain_audio ? &*weather->rain_audio : nullptr;
    const bool active=recent && recent->tick && tick-recent->tick<wetness::rain_audio_ticks;
    const auto rain=active ? recent->rain_nm : 0;
    const double progress=std::min(1.,double(rain)/rule.full_rain_nm);
    return AudioRainGainSample{rain,static_cast<float>(std::lerp(double(rule.dry_gain),double(rule.wet_gain),progress))};
}
}
