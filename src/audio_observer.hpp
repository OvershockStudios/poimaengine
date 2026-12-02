// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/audio.hpp"

namespace poima::audio_detail {
bool same_acoustic_geometry(std::span<const AcousticGeometry> a,std::span<const AcousticGeometry> b);

// The current stream owns one prepared scene. Direct-path and DSP state are
// still evaluated from the supplied poses and are never stored in this cache.
class AudioObserver {
public:
    AudioObserver();
    ~AudioObserver();
    AudioReport observe(const AudioSnapshot& snapshot,std::uint32_t frames=0);
private:
    struct Scene;
    std::unique_ptr<Scene> scene_;
};
}
