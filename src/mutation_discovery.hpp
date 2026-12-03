// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <nlohmann/json.hpp>
#include <algorithm>
#include <optional>
#include <stdexcept>
#include <string_view>

namespace poima::discovery_detail {
using Json = nlohmann::json;

inline bool has_reference(const Json& value, unsigned depth = 0) {
    if (depth > 64) return true;
    if (value.is_object()) {
        for (const auto& [key, child] : value.items()) {
            if (key == "$ref" || key == "$dynamicRef" || key == "$recursiveRef" ||
                key == "$schema" || key == "$vocabulary" || has_reference(child, depth + 1)) return true;
        }
    } else if (value.is_array()) {
        for (const auto& child : value) if (has_reference(child, depth + 1)) return true;
    }
    return false;
}

// Recognize schema positions, not names inside properties or literal defaults.
// An unfamiliar dialect, reference or keyword prevents disjointness proofs.
inline bool known_schema(const Json& schema, unsigned depth = 0) {
    if (depth > 64) return false;
    if (schema.is_boolean()) return true;
    if (!schema.is_object()) return false;
    for (const auto& [key, value] : schema.items()) {
        if (key == "properties" || key == "patternProperties" || key == "$defs" || key == "definitions") {
            if (!value.is_object()) return false;
            for (const auto& child : value) if (!known_schema(child, depth + 1)) return false;
        } else if (key == "items" || key == "additionalProperties" || key == "propertyNames" || key == "not" || key == "contains" ||
                   key == "if" || key == "then" || key == "else") {
            if (!known_schema(value, depth + 1)) return false;
        } else if (key == "oneOf" || key == "anyOf" || key == "allOf" || key == "prefixItems") {
            if (!value.is_array()) return false;
            for (const auto& child : value) if (!known_schema(child, depth + 1)) return false;
        } else if (key == "dependentRequired") {
            // JSON Schema validation 2020-12, 6.5.4: property-name literals
            // map to unique string arrays (including empty maps/arrays).
            // Recognize the constraint without rewriting or evaluating it.
            if (!value.is_object()) return false;
            for (const auto& dependencies : value) {
                if (!dependencies.is_array()) return false;
                for (auto item = dependencies.begin(); item != dependencies.end(); ++item) {
                    if (!item->is_string() || std::find(dependencies.begin(), item, *item) != item) return false;
                }
            }
        } else if (key != "type" && key != "required" && key != "const" && key != "enum" &&
                   key != "description" && key != "title" && key != "default" &&
                   key != "minLength" && key != "maxLength" && key != "pattern" &&
                   key != "minimum" && key != "maximum" && key != "exclusiveMinimum" &&
                   key != "exclusiveMaximum" && key != "multipleOf" && key != "minItems" &&
                   key != "maxItems" && key != "uniqueItems" && key != "minProperties" && key != "maxProperties") {
            return false;
        }
    }
    return true;
}
inline bool custom_key(std::string_view value) {
    return value.size() == 37 && value.starts_with("game:") &&
        std::all_of(value.begin() + 5, value.end(), [](char c) {
            return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
        });
}
enum class Match { unknown, disjoint, supported };
inline Match discriminator(const Json& branch, const char* key, std::string_view selected) {
    if (!branch.is_object() || branch.value("type", Json()) != "object" ||
        !branch.contains("properties") || !branch.at("properties").is_object() ||
        !branch.at("properties").contains(key)) return Match::unknown;
    const auto& value = branch.at("properties").at(key);
    if (!value.is_object()) return Match::unknown;
    for (const auto& [name, constraint] : value.items()) {
        if (name == "pattern" && constraint != "^game:[0-9a-f]{32}$") return Match::unknown;
        if (name == "enum" && (!constraint.is_array() || constraint.empty())) return Match::unknown;
        if (name == "type" && constraint != "string") return Match::unknown;
        if (name != "const" && name != "enum" && name != "pattern" && name != "type" &&
            name != "description" && name != "title" && name != "default") return Match::unknown;
    }
    bool witness = false;
    for (const auto& [name, constraint] : value.items()) {
        if (name == "const") {
            if (constraint != selected) return Match::disjoint;
            witness = true;
        } else if (name == "enum") {
            if (std::find(constraint.begin(), constraint.end(), Json(selected)) == constraint.end()) return Match::disjoint;
            witness = true;
        } else if (name == "pattern") {
            if (!custom_key(selected)) return Match::disjoint;
            witness = true;
        } else if (name != "type" && name != "description" && name != "title" && name != "default") {
            return Match::unknown;
        } else if (name == "type" && constraint != "string") return Match::unknown;
    }
    return witness ? Match::supported : Match::unknown;
}
inline void select_ui_variant(Json& operation, std::string_view variant) {
    const auto unsupported = "Unknown or unavailable UI mutation variant.";
    auto& properties = operation.at("properties");
    auto element = properties.find("element");
    if (element == properties.end() || !element->is_object() || !element->contains("oneOf"))
        throw std::invalid_argument(unsupported);
    auto& alternatives = element->at("oneOf");
    if (!alternatives.is_array()) throw std::invalid_argument(unsupported);
    const Json* selected = nullptr;
    for (const auto& alternative : alternatives) {
        // Only required, exact kinds prove that the alternatives cannot overlap.
        const auto match = discriminator(alternative, "kind", variant);
        if (match == Match::unknown || !alternative.contains("required"))
            throw std::invalid_argument(unsupported);
        const auto& required = alternative.at("required");
        if (!required.is_array() || std::find(required.begin(), required.end(), Json("kind")) == required.end() ||
            !alternative.at("properties").at("kind").contains("const"))
            throw std::invalid_argument(unsupported);
        if (match == Match::supported) {
            if (selected) throw std::invalid_argument(unsupported);
            selected = &alternative;
        }
    }
    if (!selected) throw std::invalid_argument(unsupported);
    alternatives = Json::array({*selected});
}
inline Json mutation_schema(const Json& transaction, std::string_view operation,
                            std::optional<std::string_view> type = {},
                            std::optional<std::string_view> variant = {}) {
    if (variant && (operation != "ui.element.set" || type))
        throw std::invalid_argument("Discovery variant applies only to ui.element.set.");
    Json result = transaction;
    auto& branches = result.at("properties").at("ops").at("items").at("oneOf");
    if (!branches.is_array() || branches.empty()) throw std::invalid_argument("Mutation discovery has no operation schemas.");
    // A reference may address a sibling by its original oneOf index. Preserve
    // the complete union if any source reference/dialect or unfamiliar schema
    // semantics could depend on its shape; still require a plain witness below.
    const bool can_prune = !has_reference(transaction) && known_schema(transaction);
    Json retained = Json::array();
    bool supported = false;
    for (const auto& branch : branches) {
        const bool composed = branch.is_object() && (branch.contains("oneOf") || branch.contains("anyOf") ||
            branch.contains("allOf") || branch.contains("not") || branch.contains("patternProperties") ||
            branch.contains("if") || branch.contains("then") || branch.contains("else"));
        if (has_reference(branch) || composed || !known_schema(branch)) { retained.push_back(branch); continue; }
        const auto op = discriminator(branch, "op", operation);
        if (op == Match::disjoint) {
            if (!can_prune) retained.push_back(branch);
            continue;
        }
        const auto component = type ? discriminator(branch, "type", *type) : Match::supported;
        // A type proof applies only to a branch whose operation is known.
        if (op == Match::supported && component == Match::disjoint) {
            if (!can_prune) retained.push_back(branch);
            continue;
        }
        if (op == Match::supported && component == Match::supported) supported = true;
        retained.push_back(branch);
    }
    if (!supported) throw std::invalid_argument("Unknown or unavailable mutation operation or component type.");
    if (variant) {
        // A nested oneOf may also have path-dependent references. Only narrow
        // after the operation union and all its source schema positions are known.
        if (!can_prune || retained.size() != 1)
            throw std::invalid_argument("UI mutation variant is unavailable in this schema.");
        select_ui_variant(retained.front(), *variant);
    }
    branches = std::move(retained);
    return result;
}
}
