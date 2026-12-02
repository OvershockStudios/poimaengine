// SPDX-License-Identifier: Apache-2.0
#include "render_geometry_page_capacity.hpp"

using namespace poima::render_geometry_page_capacity;

namespace {
constexpr Bytes quad{4*48,6*4};

constexpr Bytes cards(unsigned count) {
    Demand demand{};
    for (unsigned i=0;i<count;++i) demand.include(quad);
    return demand.capacity();
}

constexpr bool additions_fit_without_resizing() {
    const auto capacity=cards(10);
    // A removed slice is still written, so a later reincarnation appends.
    const Bytes after_removal{11*quad.vertices,11*quad.indices};
    const auto fits=[&](unsigned growth) {
        return after_removal.vertices+growth*quad.vertices<=capacity.vertices &&
            after_removal.indices+growth*quad.indices<=capacity.indices;
    };
    return fits(2) && !fits(3);
}

constexpr Bytes skewed(bool vertex_heavy) {
    Demand demand{};
    for (unsigned i=0;i<8;++i)
        demand.include(vertex_heavy ? Bytes{limits.vertices/2,256} : Bytes{256,limits.indices/2});
    return demand.capacity();
}

constexpr Bytes largest_remaining_slice() {
    Demand demand{};
    for (unsigned i=0;i<8;++i) demand.include({limits.vertices/2,256});
    demand.include({256,70*1024});
    return demand.capacity();
}

constexpr Bytes maximum_scan() {
    Demand demand{};
    for (std::size_t i=0;i<=candidate_limit;++i) demand.include(limits);
    return demand.capacity();
}

static_assert(cards(8)==Bytes{2048,256});
static_assert(cards(10)==Bytes{2560,512});
static_assert(additions_fit_without_resizing());
static_assert(skewed(true)==Bytes{limits.vertices,768});
static_assert(skewed(false)==Bytes{768,limits.indices});
static_assert(largest_remaining_slice()==Bytes{limits.vertices,89600});
static_assert(maximum_scan()==limits);
}

int main() {}
