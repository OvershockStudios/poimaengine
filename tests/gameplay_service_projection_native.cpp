// SPDX-License-Identifier: Apache-2.0
#include "gameplay_service_projection_fixture.hpp"
#include "poima/gameplay.hpp"
#include "poima/assets.hpp"
#include <bit>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string_view>

namespace {
using namespace service_projection_fixture;
using poima::Gameplay;
PoimaGameSolarLightingServicesV1 full_host(Host& host) {
    PoimaGameSolarLightingServicesV1 value{};
    auto& wetness = value.wetness;
    auto& timed = wetness.timed;
    auto& texture = timed.textured;
    auto& direction = texture.directional;
    auto& mark = direction.marks;
    auto& particle = mark.particles;
    auto& attachment = particle.attachments;
    auto& recovery = attachment.recovery;
    auto& drive = recovery.animation.drive;
    auto& capsule = drive.physical.capsule;
    auto& animation = capsule.camera_pose.animation_rate.grounding.orientation.character_stance.camera_lens.root_motion.ik.regions.actions.preferences.instances.navigation.character.animation.animation;
    auto& baseline = animation.baseline;
    baseline.version = 7;
    baseline.bytes = sizeof(value);
    baseline.context = &host;
#define STUB(table, field) table.field = &Callback<decltype(table.field)>::run
    STUB(baseline,move);
    STUB(animation,animation_get_extended); STUB(animation,animation_set_extended);
    STUB(capsule,capsule_cast);
    if (host.early == 3) {
        STUB(drive.physical,physical_rig_summary); STUB(drive.physical,physical_rig_part); STUB(drive.physical,physical_rig_command);
        STUB(recovery,physical_recovery_get); STUB(recovery,physical_recovery_request);
    }
    STUB(attachment,attachment_get); STUB(attachment,attachment_set);
    STUB(particle,particle_burst);
    STUB(mark,surface_mark);
    STUB(direction,surface_mark_direction);
    STUB(texture,surface_mark_texture);
    STUB(timed,surface_mark_timed);
    STUB(wetness,wetness_advance);
    STUB(value,solar_lighting_set);
#undef STUB
    return value;
}
}
int main(int argc, char** argv) {
    unsigned early = 0, outer = 0;
    try {
        need(argc == 2, "Usage requires the compiled fixture path");
        std::ifstream library(argv[1], std::ios::binary);
        need(library.is_open(), "Cannot read the compiled fixture");
        const std::string image{std::istreambuf_iterator<char>(library), {}};
        need(!image.empty(), "Compiled fixture is empty");
        poima::GameplayConfig config;
        config.native_aot = true;
        config.native_library = argv[1];
        config.native_sha256 = poima::sha256(std::as_bytes(std::span(image)));
        config.native_schema = schema().dump();
        for (early = 0; early < early_bytes.size(); ++early) {
            for (outer = 0; outer < (1u << outer_features.size()); ++outer) {
                Host context{0, early, outer};
                config.native_requirements = contract(early, outer);
                Gameplay gameplay(config);
                auto host = full_host(context);
                const auto original = host;
                auto& baseline = physical_rig_drive_baseline(host.wetness.timed.textured.directional.marks.particles.attachments.recovery.animation.drive);
                PoimaGameInput input{};
                input.buttons = 2;
                gameplay.tick(baseline, std::span(&input, 1), 41);
                gameplay.control(baseline, 42);
                const auto callback_count = 2 * (1 + std::popcount(outer) + bool(outer & 1u)
                    + std::array{0,0,1,5}[early] + 2 * extended_animation_visible(context));
                need(context.calls == callback_count, "Incorrect callback count");
                std::array<int, 2> result;
                std::memcpy(result.data(), gameplay.state().data(), sizeof(result));
                need(result[0] == 2 && result[1] == static_cast<int>(config.native_requirements->services_bytes), "Incorrect fixture state");
                need(std::memcmp(&host, &original, sizeof(host)) == 0, "Host bytes mutated during projection");

                const auto rejects = [&](std::string_view expected, std::uint64_t tick = 41, std::uint64_t control_tick = 42) {
                    for (bool control : {false, true}) {
                        bool rejected = false;
                        try {
                            if (control) gameplay.control(baseline, control_tick);
                            else gameplay.tick(baseline, std::span(&input, 1), tick);
                        } catch (const std::exception& error) {
                            need(error.what() == expected, error.what());
                            rejected = true;
                        }
                        need(rejected, "Invalid host or callback result was accepted");
                        need(context.calls == callback_count && std::memcmp(result.data(),gameplay.state().data(),sizeof(result)) == 0,
                             "Rejected host mutated callback state");
                    }
                };
                if (outer == 255) {
                    rejects("C# gameplay: Unexpected callback tick", 43, 43);
                    host.solar_lighting_set = nullptr;
                    host.wetness.wetness_advance = nullptr;
                    rejects("Gameplay solar lighting callback is absent.");
                    host.solar_lighting_set = original.solar_lighting_set;
                    rejects("Gameplay surface wetness callback is absent.");
                    host.wetness.wetness_advance = original.wetness.wetness_advance;
                    baseline.bytes = 576;
                    rejects("Gameplay requires services epoch 7 and the 584-byte solar lighting extension.");
                } else if (outer == 0 && early == 0) {
                    baseline.version = 8;
                    rejects("Gameplay requires services epoch 7 and at least 176 bytes.");
                }
            }
        }
        std::cout << "Native Tick/Control projection passed for 1,024 service contracts.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Early prefix index " << early << ", extension mask " << outer << ": " << error.what() << '\n';
        return 1;
    }
}
