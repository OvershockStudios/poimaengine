// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>

namespace poima::render_geometry_page_capacity {

struct Bytes {
    std::uint64_t vertices=0,indices=0;
    friend bool operator==(const Bytes&, const Bytes&)=default;
};

inline constexpr Bytes limits{1024 * 1024, 512 * 1024};
inline constexpr std::size_t candidate_limit=4096;
inline constexpr std::uint64_t granularity=256;
inline constexpr std::uint64_t growth_limit=64 * 1024;

struct Demand {
    Bytes total,largest;

    // The caller includes at most candidate_limit retained meshes plus the current mesh fitting limits.
    constexpr void include(Bytes bytes) {
        total.vertices+=bytes.vertices;
        total.indices+=bytes.indices;
        largest.vertices=std::max(largest.vertices,bytes.vertices);
        largest.indices=std::max(largest.indices,bytes.indices);
    }

    constexpr Bytes capacity() const {
        auto bytes=total;
        // Scale the less constrained role to the fraction of total demand a
        // full page of the other role can serve. Bounded sums keep the
        // largest intermediate product within uint64.
        if (bytes.vertices>limits.vertices || bytes.indices>limits.indices) {
            if (bytes.vertices*limits.indices >= bytes.indices*limits.vertices) {
                bytes.indices=(bytes.indices*limits.vertices+bytes.vertices-1)/bytes.vertices;
                bytes.vertices=limits.vertices;
            } else {
                bytes.vertices=(bytes.vertices*limits.indices+bytes.indices-1)/bytes.indices;
                bytes.indices=limits.indices;
            }
        }
        const auto round=[](std::uint64_t projected,std::uint64_t maximum_mesh,std::uint64_t limit) {
            const auto needed=std::max(projected,maximum_mesh);
            const auto with_growth=needed+std::min(needed/4,growth_limit);
            return std::min(limit,((with_growth+granularity-1)/granularity)*granularity);
        };
        return {round(bytes.vertices,largest.vertices,limits.vertices),
                round(bytes.indices,largest.indices,limits.indices)};
    }
};

} // namespace poima::render_geometry_page_capacity
