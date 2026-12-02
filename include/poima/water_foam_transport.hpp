// SPDX-License-Identifier: Apache-2.0
#pragma once

namespace poima::water {

struct FoamTransport {
    double max_depth_m;
    double min_froude;
    double half_life_s;
    double source_strength;
    bool operator==(const FoamTransport&) const = default;
};

inline constexpr double foam_min_depth_m = .02, foam_max_depth_m = 3.;
inline constexpr double foam_min_froude = .05, foam_max_froude = 4.;
inline constexpr double foam_min_half_life_s = .1, foam_max_half_life_s = 60.;
inline constexpr double min_foam_depth_m = 1e-6;

inline constexpr bool valid_foam_transport(const FoamTransport& profile) noexcept {
    return profile.max_depth_m >= foam_min_depth_m && profile.max_depth_m <= foam_max_depth_m &&
        profile.min_froude >= foam_min_froude && profile.min_froude <= foam_max_froude &&
        profile.half_life_s >= foam_min_half_life_s && profile.half_life_s <= foam_max_half_life_s &&
        profile.source_strength >= 0 && profile.source_strength <= 1;
}

}
