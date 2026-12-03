// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/weather_wind.hpp"

#include <array>
#include <cstdint>
#include <optional>
#include <string>

namespace poima {
struct FoliageWindMotion {
    std::array<double, 2> direction{};
    double tip_m=0;
    std::uint32_t period_ticks=120;
    double wavelength_m=8;
};
struct FoliageTouchMotion {
    std::string actor;
    double radius_m=1;
    double tip_m=0;
};
struct FoliageCurrentMotion {
    double sample_y=0;
    double response_s=0;
    double max_tip_m=0;
};
struct FoliageWeatherWindMotion {
    double response_s=0;
    double max_tip_m=0;
};
struct FoliageMotion {
    double root_y=0;
    double tip_y=1;
    std::optional<FoliageWindMotion> wind;
    std::optional<FoliageTouchMotion> touch;
    std::optional<FoliageCurrentMotion> current;
    std::optional<FoliageWeatherWindMotion> weather_wind;
};
struct FoliageActor {
    std::array<double, 3> feet{};
    double height=0;
};
struct FoliageMotionSample {
    // Local tip X/Z, local root height and reciprocal bending height.
    std::array<float, 4> deformation{};
    std::array<double, 3> world_tip_offset_m{};
    double touch_weight=0;
    std::optional<std::array<double, 3>> water_velocity_m_s{};
    std::optional<HorizontalWind> weather_wind_m_s{};
};

double foliage_wind_tip_speed(const FoliageMotion& motion, const std::array<double, 16>& world, std::uint64_t tick);
void validate_foliage_motion(const FoliageMotion& motion);
FoliageMotionSample sample_foliage_motion(const FoliageMotion& motion,
    const std::array<double, 16>& world, std::uint64_t tick,
    const std::optional<FoliageActor>& actor,
    const std::array<double, 3>& water_velocity_m_s={},
    const HorizontalWind& weather_wind_m_s={});
}
