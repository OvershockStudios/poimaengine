// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <cstdint>
#include <optional>

namespace poima::render_media_timing {
struct Capture {
    bool composite;
    bool split_boundary;
};

constexpr Capture select(bool composite,bool aerial,bool diagnostics,bool trace) noexcept {
    const bool active=composite && (diagnostics || trace);
    return {active,active && aerial};
}

struct SplitTicks {
    std::uint64_t aerial_table;
    std::uint64_t composite;
};

// The caller has already checked that the CPU interval cannot span a full
// wrap. The optional timestamp must lie inside the retained coarse span.
constexpr std::optional<SplitTicks> split(std::uint64_t begin,std::uint64_t between,
                                          std::uint64_t end,std::uint64_t mask) noexcept {
    const auto coarse=(end-begin)&mask;
    const auto aerial=(between-begin)&mask;
    if (aerial>coarse) return {};
    return SplitTicks{aerial,coarse-aerial};
}
}
