// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/scene.hpp"

#include <algorithm>

namespace poima::water {

inline std::uint32_t foam_transport_columns(const SceneWaterVolume& water) noexcept {
    if (!water.shore_foam_transport) return 0;
    return static_cast<std::uint32_t>(std::ranges::count_if(water.columns,
        [](const auto& column) { return column.foam_coverage_unorm()!=0; }));
}

// Must agree with water_constants.hlsli. The remaining bits carry counts
// of optical media which are attached separately by the renderer.
constexpr std::uint32_t water_grid_packet(std::uint32_t cell_count_x,std::uint32_t cell_count_z,
    bool transported_foam,bool refraction,bool displaced,bool underwater_tir=false) noexcept {
    return cell_count_x | (cell_count_z<<8u) | (transported_foam ? 1u<<6u : 0u) | (underwater_tir ? 1u<<7u : 0u) |
        (refraction ? 1u<<16u : 0u) | (displaced ? 1u<<17u : 0u);
}

}
