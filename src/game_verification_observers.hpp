// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <array>

namespace poima {

inline constexpr std::array game_verification_observers{
    "runtime.inspect", "runtime.entity", "runtime.gameplay.inspect", "runtime.ui.inspect",
    "runtime.component.get", "runtime.raycast", "runtime.water.inspect", "runtime.snow.inspect",
    "runtime.wetness.inspect", "runtime.particles.inspect", "runtime.audio.voices",
};

} // namespace poima
