// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/core.hpp"
#include <cstdint>
#include <optional>
#include <string>
namespace poima {
Reply create_project(const std::string& directory,const std::string& name,bool gameplay_source=false);
Reply inspect_project(const std::string& manifest);
Reply set_project_startup_splash(const std::string& manifest,bool enabled,const std::string& expected_manifest);
Reply configure_project(const std::string& manifest,const std::string& patch_json,const std::string& expected_manifest);
Reply configure_owned_project_input(const std::string& manifest,const std::string& owned_world,
    const std::string& patch_json,const std::string& expected_manifest);
// Resolve the entry world only after validating the existing project.
std::string project_world_path(const std::string& manifest);
// Resolve a draft's entry only after verifying its local lineage marker and project.
std::string project_draft_world_path(const std::string& manifest);
Reply list_project_source_packages();
Reply install_project_source_package(const std::string& manifest,const std::string& owned_world,const std::string& request);
Reply project_gameplay_source(const std::string& manifest,const std::string& owned_world,const std::string& request);
Reply project_verification_suite(const std::string& manifest,const std::string& owned_world,const std::string& request);
// Copies a verified native artifact and atomically adopts it into an existing
// project. Durable request receipts support deliberate exact retry/recovery;
// no gameplay module is executed and no live world/runtime is changed.
Reply adopt_project_gameplay(const std::string& manifest,const std::string& artifact_descriptor,const std::string& request_json);
Reply build_project(const std::string& manifest,const std::string& output,const std::string& runtime_root);
Reply checkpoint_project(const std::string& manifest,const std::string& output);
Reply draft_project(const std::string& checkpoint,const std::string& output,const std::string& expected_base);
Reply project_draft_changes(const std::string& checkpoint,const std::string& draft_manifest,const std::string& expected_base);
Reply integrate_project_drafts(const std::string& checkpoint,const std::string& output,const std::string& request_json);
Reply build_project_candidate(const std::string& manifest,const std::string& output,const std::string& runtime_root,
    const std::string& request);
Reply retain_project_candidate(const std::string& manifest,const std::string& owned_world,const std::string& checkpoint,
    const std::string& report_sha256);
Reply keep_project_candidate(const std::string& manifest,const std::string& checkpoint,const std::string& expected_snapshot);
Reply project_history(const std::string& directory,const std::string& project_id);
Reply project_versions(const std::string& directory,const std::string& project_id,const std::string& before={});
Reply recover_project(const std::string& checkpoint,const std::string& output,const std::string& expected_snapshot={});
Reply share_project_build(const std::string& checkpoint,const std::string& expected_bundle,const std::string& output);
Reply inspect_game(const std::string& manifest,const std::string& expected_bundle={});
struct StartupRenderOptions {
    std::optional<bool> deferred,fxaa;
    std::optional<ReconstructionMode> reconstruction;
    std::optional<std::uint32_t> samples;
};
struct GameDefinition {
    std::string root,world,camera,controller,input_profile,name,target_os,target_arch;
    std::string project_id;
    std::string manifest_sha256,executable;
    std::string gameplay_descriptor,gameplay_descriptor_sha256,gameplay_values="{}";
    std::uint64_t revision=0;
    bool audio=false, startup_splash=true;
    bool early_reflections=false;
    bool needs_audio_water_flow=false;
    bool needs_audio_bus_ducking=false;
    bool needs_audio_foliage_rustle=false;
    bool needs_audio_rain_gain=false;
    bool needs_audio_listener_depth_gain=false;
    bool needs_audio_listener_room_gain=false;
    bool needs_audio_emitter_concurrency=false;
    StartupRenderOptions startup_render;
    bool needs_sprite_particles=false;
    bool needs_particle_ribbons=false;
    bool needs_planted_footsteps=false;
    bool needs_footstep_release_audio=false;
    bool needs_particle_velocity_inheritance=false;
    bool needs_particle_emission_toggle=false;
    bool needs_particle_weather_wind=false;
    bool needs_particle_spotlights=false;
    bool needs_particle_tint_gradients=false;
    bool needs_particle_collisions=false;
    bool needs_particle_impact_bursts=false;
    bool needs_particle_impact_marks=false;
    bool needs_particle_water_contact=false;
    bool needs_particle_water_flow=false;
    bool needs_water_buoyancy=false;
    bool needs_water_currents=false;
    bool needs_water_surface_wakes=false;
    bool needs_water_body_displacement=false;
    bool needs_water_storage=false;
    bool needs_water_reservoirs=false;
    bool needs_water_overflow=false;
    bool needs_water_sheets=false;
    bool needs_water_sheet_aeration=false;
    bool needs_water_impact_foam=false;
    bool needs_collision_surfaces=false;
};
// Verifies all bundle files and their dependency closure before returning paths.
GameDefinition load_game(const std::string& manifest);
}
