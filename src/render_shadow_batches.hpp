// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/render_batches.hpp"
#include "poima/scene.hpp"
#include "render_shadow_index_ranges.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <map>
#include <optional>
#include <span>
#include <stdexcept>
#include <vector>

namespace poima::render_shadow_batches {

struct Caster {
    std::uint32_t object_index;
    std::uint32_t layer_mask;
    render_batches::Key key;
    std::span<const render_shadow_index_ranges::Range> ranges{};
    bool groupable = false;
};

inline render_shadow_index_ranges::Range range_at(const Caster& caster, std::size_t layer) {
    return caster.ranges.empty() ? render_shadow_index_ranges::Range{0, caster.key.count} : caster.ranges[layer];
}

inline std::uint32_t checked_layer_mask(std::size_t count, std::uint32_t layer_count) {
    static_assert(max_shadow_views < std::numeric_limits<std::uint32_t>::digits);
    if (layer_count > max_shadow_views)
        throw std::invalid_argument("Shadow batch layer count exceeds the shadow view limit.");
    if (count > std::numeric_limits<std::uint32_t>::max())
        throw std::length_error("Shadow batch candidate count exceeds UINT32_MAX.");
    return (std::uint32_t{1} << layer_count) - 1;
}

inline void validate_membership(const Caster& caster, std::uint32_t layer_count, std::uint32_t valid_mask) {
    if (caster.layer_mask & ~valid_mask)
        throw std::invalid_argument("Shadow batch caster mask names an unavailable view.");
    if (!caster.ranges.empty() && caster.ranges.size() != layer_count)
        throw std::invalid_argument("Shadow batch index ranges must cover its view slots.");
}

inline std::vector<std::vector<render_batches::Batch>> plan_direct(
    std::span<const Caster> input, std::uint32_t layer_count, bool instancing,
    std::uint32_t valid_mask, std::span<const std::uint8_t> grouped) {
    std::vector<std::vector<render_batches::Batch>> result(layer_count);
    for (std::size_t i = 0; i < input.size(); ++i) {
        const auto& current = input[i];
        auto remaining = current.layer_mask;
        validate_membership(current, layer_count, valid_mask);
        if (!remaining) continue;
        const bool aliased = !grouped.empty() && grouped[i];
        if (aliased && current.ranges.empty()) continue;

        // A batch can extend only across adjacent source slots that share
        // this layer, the exact resource key and consecutive object indices.
        std::uint32_t adjacent_layers = 0;
        if (instancing && i != 0 && (grouped.empty() || !grouped[i - 1])) {
            const auto& previous = input[i - 1];
            adjacent_layers = remaining & previous.layer_mask;
            if (adjacent_layers &&
                (std::uint64_t{previous.object_index} + 1 != current.object_index || previous.key != current.key))
                adjacent_layers = 0;
        }

        while (remaining) {
            const auto layer = static_cast<std::size_t>(std::countr_zero(remaining));
            auto& batches = result[layer];
            const auto range = range_at(current, layer);
            if (!current.ranges.empty() && (!range.count || range.first > current.key.count ||
                range.count > current.key.count - range.first || range.first % 3 || range.count % 3))
                throw std::invalid_argument("Shadow batch index range is outside its original triangle list.");
            if (!aliased) {
                if ((adjacent_layers & (std::uint32_t{1} << layer)) && range == range_at(input[i - 1], layer))
                    ++batches.back().count;
                else batches.push_back({static_cast<std::uint32_t>(i), 1});
            }
            remaining &= remaining - 1;
        }
    }
    return result;
}

inline std::vector<std::vector<render_batches::Batch>> plan(
    std::span<const Caster> input, std::uint32_t layer_count, bool instancing) {
    return plan_direct(input, layer_count, instancing, checked_layer_mask(input.size(), layer_count), {});
}

struct Batch {
    std::uint32_t first, count;
    std::optional<std::uint32_t> alias_offset;
};

struct GroupedPlan {
    std::vector<std::vector<Batch>> views;
    // Each alias references an original object record. One equal view/range
    // signature shares the same aliases in every view in its mask.
    std::vector<std::uint32_t> aliases;
};

struct GroupKey {
    render_batches::Key geometry;
    std::uint32_t layer_mask;
    std::array<render_shadow_index_ranges::Range, max_shadow_views> ranges{};
    friend auto operator<=>(const GroupKey&, const GroupKey&) = default;
};

inline GroupedPlan plan_grouped(std::span<const Caster> input, std::uint32_t layer_count,
                                bool instancing, std::size_t alias_budget) {
    const auto valid_mask = checked_layer_mask(input.size(), layer_count);
    GroupedPlan result{.views = std::vector<std::vector<Batch>>(layer_count), .aliases = {}};
    std::vector<std::uint8_t> grouped;
    if (instancing && alias_budget >= 2) {
        std::map<GroupKey, std::size_t> indices;
        std::vector<std::vector<std::uint32_t>> members;
        for (std::uint32_t i = 0; i < input.size(); ++i) {
            const auto& caster = input[i];
            if (!caster.groupable || !caster.layer_mask) continue;
            validate_membership(caster, layer_count, valid_mask);
            GroupKey key{.geometry = caster.key, .layer_mask = caster.layer_mask};
            for (auto mask = caster.layer_mask; mask; mask &= mask - 1) {
                const auto layer = std::countr_zero(mask);
                key.ranges[layer] = range_at(caster, layer);
            }
            const auto [entry, new_group] = indices.try_emplace(key, members.size());
            if (new_group) members.emplace_back();
            members[entry->second].push_back(i);
        }

        for (const auto& group : members) {
            if (group.size() < 2 || group.size() > alias_budget - result.aliases.size()) continue;
            const auto first = group.front();
            bool adjacent = true;
            for (std::size_t i = 1; i < group.size(); ++i) {
                const auto previous = group[i - 1];
                const auto current = group[i];
                if (current != previous + 1 ||
                    input[current].object_index != std::uint64_t{input[previous].object_index} + 1) {
                    adjacent = false;
                    break;
                }
            }
            // Preserve the existing upload and commands for dense adjacent runs.
            if (adjacent) continue;
            if (grouped.empty()) grouped.resize(input.size());
            const auto offset = static_cast<std::uint32_t>(result.aliases.size());
            for (auto index : group) {
                result.aliases.push_back(input[index].object_index);
                grouped[index] = 1;
            }
            for (auto mask = input[first].layer_mask; mask; mask &= mask - 1) {
                const auto layer = std::countr_zero(mask);
                result.views[layer].push_back({first, static_cast<std::uint32_t>(group.size()), offset});
            }
        }
    }

    auto direct = plan_direct(input, layer_count, instancing, valid_mask, grouped);
    for (std::size_t layer = 0; layer < direct.size(); ++layer) {
        auto& view = result.views[layer];
        const auto alias_batches = view.size();
        view.reserve(alias_batches + direct[layer].size());
        for (const auto& batch : direct[layer])
            view.push_back({batch.first, batch.count, std::nullopt});
        std::inplace_merge(view.begin(), view.begin() + alias_batches, view.end(),
                           [](const Batch& a, const Batch& b) { return a.first < b.first; });
    }
    return result;
}

} // namespace poima::render_shadow_batches
