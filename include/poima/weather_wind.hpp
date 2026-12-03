// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <array>
#include <cmath>
#include <cstdint>

namespace poima {

// Horizontal air velocity in metres per second along world +X and +Z.
using HorizontalWind = std::array<double, 2>;
inline constexpr double weather_wind_axis_limit_m_s = 100.0;

inline bool valid_weather_wind(const HorizontalWind& value) noexcept {
    return std::abs(value[0]) <= weather_wind_axis_limit_m_s &&
        std::abs(value[1]) <= weather_wind_axis_limit_m_s;
}

struct WeatherWindSample {
    HorizontalWind velocity_m_s{};
    std::uint64_t sample_tick = 0;
    bool operator==(const WeatherWindSample&) const = default;
};

} // namespace poima
