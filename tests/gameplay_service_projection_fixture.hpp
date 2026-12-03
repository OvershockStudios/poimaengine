// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/gameplay_compatibility.hpp"
#include <nlohmann/json.hpp>
#include <array>
#include <cstring>
#include <stdexcept>

namespace service_projection_fixture {
using Json = nlohmann::json;
using namespace poima::gameplay_abi;
inline constexpr std::array outer_features{
    item_attachment_feature, particle_burst_feature, surface_mark_feature, surface_mark_direction_feature,
    surface_mark_texture_feature, surface_mark_timed_feature, surface_wetness_feature, solar_lighting_feature
};
inline constexpr std::array<unsigned, 8> outer_bytes{528, 536, 544, 552, 560, 568, 576, 584};
inline constexpr std::array<unsigned, 4> early_bytes{176, 192, 400, 512};
inline void need(bool valid, const char* message) {
    if (!valid) throw std::runtime_error(message);
}
inline Json schema() {
    return {{"identity","Poima.Tests.ServiceViewProjection"},{"bytes",8},
        {"fields",Json::array({{{"name","calls"},{"kind","int32"},{"offset",0},{"bytes",4}},
                              {{"name","bytes"},{"kind","int32"},{"offset",4},{"bytes",4}}})}};
}
inline Contract contract(unsigned early, unsigned outer) {
    Contract value;
    value.services_bytes = early_bytes.at(early);
    if (early == 1) value.features.push_back(animation_feature);
    if (early == 2) value.features.push_back(capsule_cast_feature);
    if (early == 3) {
        value.features.push_back(physical_rig_feature);
        value.features.push_back(physical_recovery_feature);
    }
    for (std::size_t index = 0; index < outer_features.size(); ++index) {
        if (outer & (1u << index)) {
            value.features.push_back(outer_features[index]);
            value.services_bytes = outer_bytes[index];
        }
    }
    return value;
}
struct Host {
    int calls = 0;
    unsigned early, outer;
};
inline bool extended_animation_visible(const Host& host) {
    // The frozen capsule prefix copies earlier callbacks. Surface mark and
    // later views explicitly clear unnegotiated extensions.
    return host.early == 1 || (host.early == 2 && host.outer < 4);
}
template<class Function> struct Callback;
template<class... Args> struct Callback<int32_t (POIMA_CALL *)(void*, Args...)> {
    static int32_t POIMA_CALL run(void* context, Args...) {
        ++static_cast<Host*>(context)->calls;
        return 158;
    }
    static void inspect(const PoimaGameServices& services, std::size_t offset, bool expected) {
        if (offset + sizeof(&run) > services.bytes) {
            need(!expected, "Requested callback is beyond its projected byte count");
            return;
        }
        decltype(&run) callback;
        std::memcpy(&callback, reinterpret_cast<const char*>(&services) + offset, sizeof(callback));
        need(bool(callback) == expected, "Projected callback presence differs");
        if (expected) need(callback(services.context, Args{}...) == 158, "Projected callback failed");
    }
};
template<class Member, class Services>
void inspect(const PoimaGameServices& baseline, Member Services::*, std::size_t offset, bool expected) {
    Callback<Member>::inspect(baseline, offset, expected);
}
#define FIELD(services, member, expected) \
    inspect(baseline, &services::member, offsetof(services, member), expected)
inline void inspect(const PoimaGameServices& baseline, const Host& host) {
    need(baseline.version == 7, "Unexpected projected epoch");
    FIELD(PoimaGameServices, move, true);
    FIELD(PoimaGameAnimationServicesV1, animation_get_extended, extended_animation_visible(host));
    FIELD(PoimaGameAnimationServicesV1, animation_set_extended, extended_animation_visible(host));
    FIELD(PoimaGameCapsuleQueryServicesV1, capsule_cast, host.early == 2);
    FIELD(PoimaGamePhysicalRigServicesV1, physical_rig_summary, host.early == 3);
    FIELD(PoimaGamePhysicalRigServicesV1, physical_rig_part, host.early == 3);
    FIELD(PoimaGamePhysicalRigServicesV1, physical_rig_command, host.early == 3);
    FIELD(PoimaGamePhysicalRecoveryServicesV1, physical_recovery_get, host.early == 3);
    FIELD(PoimaGamePhysicalRecoveryServicesV1, physical_recovery_request, host.early == 3);
    FIELD(PoimaGameItemAttachmentServicesV1, attachment_get, host.outer & 1u);
    FIELD(PoimaGameItemAttachmentServicesV1, attachment_set, host.outer & 1u);
    FIELD(PoimaGameParticleServicesV1, particle_burst, host.outer & 2u);
    FIELD(PoimaGameSurfaceMarkServicesV1, surface_mark, host.outer & 4u);
    FIELD(PoimaGameSurfaceMarkDirectionServicesV2, surface_mark_direction, host.outer & 8u);
    FIELD(PoimaGameSurfaceMarkTextureServicesV3, surface_mark_texture, host.outer & 16u);
    FIELD(PoimaGameSurfaceMarkTimedServicesV4, surface_mark_timed, host.outer & 32u);
    FIELD(PoimaGameWetnessServicesV1, wetness_advance, host.outer & 64u);
    FIELD(PoimaGameSolarLightingServicesV1, solar_lighting_set, host.outer & 128u);
}
#undef FIELD
}
