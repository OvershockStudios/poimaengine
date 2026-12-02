// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/gameplay_compatibility.hpp"
#include "poima/components.hpp"
#include <memory>
#include <optional>
#include <cstdint>
#include <span>
#include <string>
#include <vector>
namespace poima {
struct GameplayConfig {
    std::string hostfxr,bridge,assembly,type;
    bool native_aot=false;
    std::string native_library,native_sha256,native_schema;
    // Verified artifact requirements are control metadata, not saved state.
    std::optional<gameplay_abi::Contract> native_requirements;
    // Optional CoreCLR diagnostics, outside authoritative gameplay/save state.
    bool profile_callbacks=false;
};
gameplay_abi::Contract parse_gameplay_service_contract(const std::string&);
void validate_gameplay_schema(const std::string& schema);
std::string validate_gameplay_values(const std::string& schema,const std::string& values);
PoimaEntityId gameplay_id(const std::string& value);
std::string gameplay_id(PoimaEntityId value);
// restore registers the trusted module but skips Initialize. Its caller must
// validate/install complete typed state before exposing the instance to Tick.
enum class GameplayInitialization { defaults, restore };
// Control-plane metadata/edits use JSON. Tick calls use only the POD ABI above.
class Gameplay {
    struct Impl;std::unique_ptr<Impl> impl_;
public:
    static bool available();
    static bool native_available();
    static std::string collect();
    // Per-instance availability gates optional frozen-resource services before
    // the matched bridge/module constructs the game. Null uses host defaults.
    Gameplay(const GameplayConfig&,const Gameplay* previous=nullptr,GameplayInitialization initialization=GameplayInitialization::defaults,
        std::optional<gameplay_abi::Contract> available=std::nullopt);
    ~Gameplay();
    Gameplay(const Gameplay&)=delete;
    Gameplay& operator=(const Gameplay&)=delete;
    std::string inspect() const;
    // Cached managed observations only; never performs collection or simulation.
    std::string callback_metrics() const;
    // Passive on-query process-global CLR/lifetime observations; never collects.
    std::string memory_snapshot() const;
    const std::vector<components::Schema>& component_schemas() const;
    bool requires_item_attachment_contact() const;
    bool requires_item_attachment_surface() const;
    bool requires_item_attachment_recovery() const;
    bool requires_item_attachment_release() const;
    bool requires_item_attachment_pickup() const;
    bool requires_item_pickup_orientation() const;
    bool requires_item_attachment_aim() const;
    bool requires_ik_clearance() const;
    bool requires_item_pickup_clearance() const;
    bool requires_item_pickup_pose() const;
    bool requires_item_pickup_blend() const;
    bool requires_item_pickup_steering() const;
    bool requires_item_pickup_hand_fallback() const;
    void validate_services(const gameplay_abi::Contract& available) const;
    void edit(const std::string& values);
    // Cached field offsets; no JSON/reflection/allocation on success. Null IDs
    // are allowed, every non-null schema-declared entity field must resolve.
    void validate_entity_references(components::EntityExists,void* context) const;
    std::vector<std::uint64_t>& state();
    void control(const PoimaGameServices&,std::uint64_t tick);
    void tick(const PoimaGameServices&,std::span<const PoimaGameInput>,std::uint64_t tick);
};
}
