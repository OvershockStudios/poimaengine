// SPDX-License-Identifier: Apache-2.0
#include "poima/gameplay_compatibility.hpp"
#include <nlohmann/json.hpp>
#include <iostream>
#include <stdexcept>

using namespace poima::gameplay_abi;
using Json = nlohmann::json;

namespace {
bool navigation_available = true;

Json wire(const Contract& contract) {
    return {{"call_version", contract.call_version}, {"call_bytes", contract.call_bytes},
        {"services_version", contract.services_version}, {"services_bytes", contract.services_bytes},
        {"features", contract.features}};
}
}

// Exercise both outputs of the compiled host catalog in every configuration.
bool poima::runtime_navigation_available() noexcept { return navigation_available; }

int main() {
    try {
        const auto full = available_contract();
        Json cases = Json::object();
        for (const auto& feature : full.features) {
            auto required = full;
            const auto valid = [&](const Contract& declaration) {
                return compatibility_error(declaration, full).empty();
            };
            if (!valid(required)) throw std::runtime_error(compatibility_error(required, full));
            bool changed;
            do {
                changed = false;
                for (const auto& candidate : full.features) {
                    if (candidate == feature || candidate == baseline_feature) continue;
                    auto smaller = required;
                    if (!std::erase(smaller.features, candidate)) continue;
                    smaller.services_bytes = service_prefix_bytes(smaller);
                    if (valid(smaller)) {
                        required = std::move(smaller);
                        changed = true;
                    }
                }
            } while (changed);

            auto unnamed = required;
            std::erase(unnamed.features, feature);
            if (compatibility_error(required, unnamed).empty())
                throw std::runtime_error("Service allocation granted a missing feature: " + feature);

            Json missing = Json::array();
            for (const auto& dependency : required.features) {
                if (dependency == feature) continue;
                auto reduced = required;
                std::erase(reduced.features, dependency);
                reduced.services_bytes = service_prefix_bytes(reduced);
                if (valid(reduced)) throw std::runtime_error("Redundant gameplay dependency: " + dependency);
                missing.push_back(wire(reduced));
            }
            cases[feature] = {{"required", wire(required)}, {"missing", missing}};
        }
        navigation_available = false;
        std::cout << Json{{"host", wire(full)}, {"host_without_navigation", wire(available_contract())},
            {"cases", cases}}.dump() << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
