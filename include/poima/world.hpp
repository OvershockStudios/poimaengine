// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/scene.hpp"
#include "poima/profiler.hpp"
#include "poima/player_poll.hpp"
#include "poima/player_readiness.hpp"
#include "poima/runtime.hpp"
#include <memory>
#include <string>
#include <string_view>

namespace poima {
enum class WorldOpenMode { authoring, read_only_runtime };
struct WorldPackageAsset { std::string filename,sha256;std::uint64_t bytes=0; };
struct WorldPackageContent {
    std::string document;
    std::vector<WorldPackageAsset> assets;
    // Immutable declared source/license records are separate from cooked data.
    std::vector<WorldPackageAsset> provenance_records;
    std::string asset_credits;
    std::uint64_t revision=0;
    bool needs_audio=false;
    bool needs_audio_room_reverb=false;
    bool needs_audio_room_listener_fade=false;
    bool needs_audio_portals=false;
    bool needs_audio_water_flow=false;
    bool needs_audio_bus_ducking=false;
    bool needs_audio_foliage_rustle=false;
    bool needs_audio_rain_gain=false;
    bool needs_audio_listener_depth_gain=false;
    bool needs_audio_listener_room_gain=false;
    bool needs_audio_emitter_concurrency=false;
    bool needs_navigation=false;
    bool needs_particles=false;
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
    bool needs_surface_mark_masks=false;
    bool needs_model_vertex_colors=false;
    bool needs_mesh_lod=false;
    bool needs_mesh_lod_anchor=false;
    bool needs_surface_layer=false;
    bool needs_surface_layer_triplanar=false;
    bool needs_diffuse_transmission=false;
    bool needs_geometric_specular_aa=false;
    bool needs_alpha_coverage_images=false;
    bool needs_normal_variance_images=false;
    bool needs_bc7_material_images=false;
    bool needs_material_displacement=false;
    bool needs_water_rain=false;
    bool needs_output_grade=false;
    bool needs_tone_mapping=false;
    bool needs_tone_mapping_aces2_sdr=false;
    bool needs_water_ripples=false;
    bool needs_water_wave_layers=false;
    bool needs_water_listener_audio=false;
    bool needs_water_optics=false;
    bool needs_water_refraction=false;
    bool needs_water_screen_space_underwater_tir=false;
    bool needs_water_caustics=false;
    bool needs_water_shore_foam=false;
    bool needs_water_foam_bathymetry=false;
    bool needs_water_foam_transport=false;
    bool needs_water_continuous_surface=false;
    bool needs_water_foam_surface=false;
    bool needs_water_terrain_fit=false;
    bool needs_water_surface_swell=false;
    bool needs_water_swell_variation=false;
    bool needs_water_rough_reflection=false;
    bool needs_water_solar_scattering=false;
    bool needs_water_sun_shafts=false;
    bool needs_water_offshore=false;
    bool needs_screen_reflections=false;
    bool needs_screen_contact_shadows=false;
    bool needs_screen_diffuse_bounce=false;
    bool needs_irradiance_volumes=false;
    bool needs_solar_irradiance=false;
    bool needs_screen_diffuse_bounce_half_resolution=false;
    bool needs_depth_of_field=false;
    bool needs_foliage_motion=false;
    bool needs_foliage_water_current=false;
    bool needs_foliage_weather_wind=false;
    bool needs_height_fog=false;
    bool needs_snow_water=false;
    bool needs_snow_material_displacement=false;
    bool needs_physics_checkpoint=false;
    bool needs_auto_exposure=false;
    bool needs_atmosphere_sky=false;
    bool needs_orbital_atmosphere=false;
    bool needs_aerial_perspective=false;
    bool needs_water_atmosphere_reflection=false;
    bool needs_volumetric_clouds=false;
    bool needs_cloud_shadows=false;
    bool needs_cloud_depth_composition=false;
};
enum class WorldRequestScope { standalone, shared_headless, shared_editor };
struct WorldRuntimeStatus {
    bool available=false,active=false;
    std::string session_id;
    std::uint64_t tick=0,authored_revision=0,structure_revision=0,ui_revision=0,control_sequence=0;
    std::uint64_t material_revision=0;
    std::string presentation_source_id;
};
struct WorldGameplayStatus {
    bool active=false;
    std::string session_id;
    std::uint64_t tick=0,revision=0;
};
struct WorldComponentStatus {
    bool active=false;
    std::string session_id;
    std::uint64_t tick=0,revision=0;
};
struct WorldProfilerContext {
    std::array<char,33> session{};
    std::int64_t tick=-1;
};
// Owned presentation values; immutable clip/mesh assets are retained by shared ownership.
struct WorldAudioState {
    std::string session_id,listener;
    std::uint64_t tick=0;
    AudioSnapshot snapshot;
    std::vector<SoundVoice> voices;
};
struct WorldTickAdvance {
    std::uint64_t committed_tick=0,current_tick=0;
    bool replaced=false,save_serviced=false;
};
struct WorldSaveStatus {
    std::uint64_t generation=0;
    std::string root;
};
struct EditorCamera {
    Matrix4 world=identity_matrix();
    double vertical_fov=60,near_plane=.1,far_plane=1000;
};
struct WorldCameraInfo {
    std::string id;
    double vertical_fov=60,near_plane=.1,far_plane=1000;
};
struct WorldControllerInfo { std::string id,camera; };
// One synchronous shared authoring/runtime session. Owns the cooperative writer
// lock; callers serialize access. Snapshots own presentation data, not GUI state.
class WorldSession {
    struct Impl;
    std::unique_ptr<Impl> impl_;
public:
    // Packaged hosts supply their verified bundle root so save output cannot
    // write anywhere inside it. The default protects the world's parent folder.
    explicit WorldSession(const std::string& utf8_path,WorldOpenMode mode=WorldOpenMode::authoring,
        const std::string& protected_root={});
    ~WorldSession();
    // Host-owner startup policy; no RPC can add tools or grant build authority.
    void configure_development_profiles(const std::string& profile_file);
    // Owner-only observer for synchronous playback; RPC cannot register it.
    void observe_blocking_player(PlayerProgressObserver observer);
    // Standalone bundle owner only. The next blocking play consumes this flag.
    void enable_startup_splash();
    // A closing desktop owner can retire its tools without blocking its pump.
    void begin_development_shutdown();
    bool development_shutdown_complete() const noexcept;
    WorldSession(const WorldSession&)=delete;
    WorldSession& operator=(const WorldSession&)=delete;
    std::string request(std::string_view json_rpc,WorldRequestScope scope=WorldRequestScope::standalone);
    bool closed() const;
    // Shared-headless owner pump only: one frame per poll, no worker calls or
    // borrowed Runtime lifetime. The driver pumps after its complete RPC batch.
    bool poll_player();
    // Shared CLI owner only; wait_ms is interruptible by transport readiness.
    PlayerPollResult poll_player_cooperative();
    bool player_active() const;
    // Owner terminal report/teardown before host shutdown; never disconnect alone.
    void stop_player();
    // Owner-thread diagnostic recorder; borrowed only within this session lifetime.
    profiling::Recorder& profiler() noexcept;
    WorldProfilerContext profiler_context() const;
    WorldRuntimeStatus runtime_status() const;
    // Owned logical UI projection, cached until UI changes. No scene/asset
    // extraction, camera validation, simulation or storage work.
    std::shared_ptr<const ui::Presentation> runtime_ui_presentation() const;
    // Owner-only automatic playback: exactly one atomic tick, then any queued
    // save/load service. No RPC receipt is created. Success is committed even
    // if a later presentation operation fails; never retry it as a new tick.
    // A replacement's current_tick belongs to the fresh runtime. The caller
    // must reacquire its identity and release old input before continuing.
    WorldTickAdvance advance_tick(const std::string& expected_session,std::uint64_t expected_tick,
        const std::vector<RuntimeInput>& inputs={});
    // Owner-thread observation of one committed runtime boundary. Requires a
    // rigid runtime Camera; no DSP, device work, simulation advance or file I/O.
    WorldAudioState audio_state(const std::string& expected_session,std::uint64_t expected_tick,
        const std::string& listener) const;
    // Counters only: does not serialize gameplay schema or field values.
    WorldGameplayStatus gameplay_status() const;
    WorldComponentStatus component_status() const;
    // Session configuration only; does not inspect or create storage files.
    WorldSaveStatus save_status() const;
    std::vector<std::pair<std::string,std::string>> runtime_hierarchy() const;
    // Validates the complete typed asset closure; no storage writes.
    WorldPackageContent package_content() const;
    SceneSnapshot authored_snapshot(const EditorCamera& camera) const;
    SceneSnapshot runtime_snapshot(const EditorCamera& camera) const;
    // Camera metadata is sorted by ID. Live enumeration/snapshots require an
    // active runtime and use its frozen camera components even after authoring
    // edits or deletion. These queries never advance simulation or write storage.
    std::vector<WorldCameraInfo> cameras(bool live) const;
    std::vector<WorldControllerInfo> controllers(bool live) const;
    SceneSnapshot authored_camera_snapshot(const std::string& camera_id) const;
    SceneSnapshot runtime_camera_snapshot(const std::string& camera_id) const;
    // One transient local transform; rebuilds hierarchy, lights and skin palettes
    // without changing authored state, history, receipts or the normal cache.
    SceneSnapshot authored_preview(const EditorCamera& camera,const std::string& entity,
        const std::array<double,3>& position,const std::array<double,4>& rotation,
        const std::array<double,3>& scale) const;
};
// Persistent authored-world service over newline-delimited JSON-RPC 2.0.
// Simulation/renderer state is deliberately not stored in this document.
int run_world_session(const std::string& utf8_path,const std::string& development_profiles={});
}
