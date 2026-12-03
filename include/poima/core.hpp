// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/water_optics.hpp"

#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>
#include "poima/scene.hpp"
#include "poima/gpu_memory.hpp"

namespace poima {

// Actual compiled runtime query backend, independent of any world binding.
bool runtime_navigation_available() noexcept;

struct HostInfo {
    std::string os;
    std::string kernel;
    bool wsl = false;
    std::uint32_t logical_cpus = 0;
    std::uint64_t physical_memory_bytes = 0;
};

struct GraphicsDevice {
    std::string name;
    std::string type;
    std::string api_version;
    std::uint32_t vendor_id = 0;
    std::uint32_t device_id = 0;
    bool hardware = false;
    bool api_at_least_1_3 = false;
    bool graphics_queue = false;
};

struct GraphicsProbe {
    std::string status;
    std::string loader_api_version;
    std::string detail;
    std::vector<GraphicsDevice> devices;
};

struct DoctorOptions {
    bool graphics = false;
    bool require_hardware = false;
};

enum class SceneDebugView : std::uint32_t { color, depth, shading_normal, motion, motion_validity, ambient_occlusion };
constexpr std::string_view scene_debug_view_name(SceneDebugView view) {
    switch(view) {
    case SceneDebugView::color: return "color";
    case SceneDebugView::depth: return "depth";
    case SceneDebugView::shading_normal: return "shading_normal";
    case SceneDebugView::motion: return "motion";
    case SceneDebugView::motion_validity: return "motion_validity";
    case SceneDebugView::ambient_occlusion: return "ambient_occlusion";
    }
    return "invalid";
}

enum class AmbientOcclusionMode : std::uint32_t { none, gtao };
enum class AmbientOcclusionQuality : std::uint32_t { low, medium, high };
constexpr std::string_view ambient_occlusion_mode_name(AmbientOcclusionMode mode) {
    switch(mode) { case AmbientOcclusionMode::none: return "none"; case AmbientOcclusionMode::gtao: return "gtao"; }
    return "invalid";
}
constexpr std::string_view ambient_occlusion_quality_name(AmbientOcclusionQuality quality) {
    switch(quality) {
    case AmbientOcclusionQuality::low: return "low";
    case AmbientOcclusionQuality::medium: return "medium";
    case AmbientOcclusionQuality::high: return "high";
    }
    return "invalid";
}
struct AmbientOcclusionOptions {
    AmbientOcclusionMode mode=AmbientOcclusionMode::none;
    AmbientOcclusionQuality quality=AmbientOcclusionQuality::medium;
    float radius=1;
};

enum class ReconstructionMode : std::uint32_t { none, fsr3_native, fsr3_quality, fsr3_balanced, fsr3_performance };
constexpr std::string_view reconstruction_mode_name(ReconstructionMode mode) {
    switch(mode) {
    case ReconstructionMode::none: return "none";
    case ReconstructionMode::fsr3_native: return "fsr3_native";
    case ReconstructionMode::fsr3_quality: return "fsr3_quality";
    case ReconstructionMode::fsr3_balanced: return "fsr3_balanced";
    case ReconstructionMode::fsr3_performance: return "fsr3_performance";
    }
    return "invalid";
}

struct SceneProductProbe { std::uint32_t x=0,y=0; };
inline constexpr std::uint8_t motion_valid_code=255;
inline constexpr std::uint8_t surface_mark_reactive_code=128;
// Native qualification data from the pinned SDK; not a portable radiance format.
struct Fsr3HistorySample {
    std::array<float,4> masks{},previous_history{},current_history{};
    float luma_instability=0;
    bool previous_history_available=false,previous_history_used=false;
    std::uint64_t sdk_dispatch_sequence=0;
    std::array<std::uint32_t,4> sdk_resource_indices{};
};
struct SceneProductWaterRay {
    std::uint32_t x=0, y=0, flags=0, interface_kind=0;
    std::array<float,3> direction{};
    float limit_m=0, water_m=0, interface_m=-1, water_before_interface_m=0;
};
struct SceneProductSample {
    std::uint32_t x=0,y=0;
    float depth=1;
    float raw_ambient_visibility=1,ambient_visibility=1;
    std::array<float,3> shading_normal{};
    std::array<float,2> motion{};
    bool surface_valid=false,motion_valid=false;
    std::array<float,3> raw_hdr{},resolved_hdr{};
    std::uint32_t resolved_x=0,resolved_y=0;
    std::optional<Fsr3HistorySample> fsr3_history;
    std::uint8_t motion_validity_code=0; // Exact byte from the R8 correspondence image.
};
struct RenderOptions {
    std::uint32_t frames = 120;
    std::uint32_t width = 960;
    std::uint32_t height = 540;
    int gpu = -1;
    bool allow_software = false;
    std::string capture;
    std::uint32_t samples = 4; // Scene capture only; the triangle remains single-sampled.
    bool culling = true;
    bool draw_instancing = true; // Consecutive compatible draws; false selects one command per instance.
    bool deferred = false; // Single-sample opaque material/lighting split.
    AmbientOcclusionOptions ambient_occlusion;
    SceneDebugView scene_debug_view = SceneDebugView::color;
    ReconstructionMode reconstruction = ReconstructionMode::none;
    std::vector<SceneProductProbe> scene_product_probes; // At most 64; sampled only by captures at one sample.
    bool clustered_lighting = true; // False selects the complete all-light reference path.
    std::uint32_t frames_in_flight = 2; // Bounded submission slots; 1 selects serialized retirement.
    bool profile = false;
    bool capture_exclusive = false; // Native host policy; not a user-controlled RPC parameter.
    bool fsr3_history_probes = false; // Native SDK qualification only; requires enabled reconstruction and capture probes.
    std::optional<ShadowFilter> shadow_filter; // Omission inherits authored environment; legacy scenes resolve to point PCF.
    std::uint32_t viewmodel_samples = 1; // Independent foreground samples: 1, 2, 4 or 8.
    bool fxaa = false; // Single-sample color rendering without reconstruction.
    bool gpu_visibility = false; // Optional indirect world-camera draws on supported Vulkan adapters.
};

struct TimingSummary { std::uint64_t samples=0;double total_ms=0,min_ms=0,max_ms=0,last_ms=0; };
inline constexpr std::size_t max_mesh_lod_observations=64;
struct MeshLodObservation {
    std::string id;
    std::uint32_t tier=0;
};
struct MeshLodDiagnostics {
    std::array<std::uint32_t,max_mesh_lod_levels+1> tier_counts{};
    std::vector<MeshLodObservation> sample;
};
struct DrawCounts {
    std::uint64_t objects=0,camera_draws=0,camera_culled=0,camera_triangles=0;
    std::uint64_t camera_batches=0,shadow_batches=0; // Actual geometry commands; draws retain instance counts.
    std::uint64_t skinned_instances=0,skinned_vertices=0;
    std::uint64_t shadow_views=0,shadow_candidates=0,shadow_draws=0,shadow_culled=0,shadow_triangles=0;
    std::uint64_t shadow_reused_views=0;
    std::uint64_t displacement_requested=0,displacement_draws=0,displacement_patches=0;
    std::uint64_t displacement_rejected_patches=0;
    std::uint32_t displacement_segment_cap=0,displacement_budget_groups=0,displacement_rejected_groups=0;
    bool displacement_budget_fallback=false,displacement_group_limit=false;
    std::uint64_t streamed_draws=0,streamed_vertex_bytes=0,streamed_index_bytes=0;
    std::uint64_t sprite_instances=0,sprite_batches=0;
    std::shared_ptr<const MeshLodDiagnostics> mesh_lod{};
    std::uint64_t gpu_visibility_candidates=0,gpu_visibility_visible=0,gpu_visibility_batches=0,gpu_visibility_bytes=0;
};
struct LightAssignmentDiagnostics {
    bool requested=true,active=false,statistics_available=false;
    std::array<std::uint32_t,3> grid{};
    std::uint64_t light_count=0,global_lights=0,cluster_count=0,capacity=0;
    // Logical conservative memberships, including overflowing clusters; not
    // executed shading operations or a performance estimate.
    std::uint64_t candidate_references=0,overflow_clusters=0,max_candidates=0,buffer_bytes=0;
    std::string fallback_reason;
};
struct ViewmodelDiagnostics {
    bool rendered=false;
    std::uint32_t output_width=0,output_height=0;
    // Logical attachment, constant/object, cluster and readback payload.
    // This is not the Vulkan allocator's measured heap consumption.
    std::uint64_t logical_bytes=0;
    DrawCounts draws;
    LightAssignmentDiagnostics light_assignment;
    std::uint32_t samples=1; // Selected foreground count, including configured empty views.
};
struct FrameExecutionDiagnostics {
    std::uint32_t limit=2;
    std::uint64_t submitted=0,outstanding=0,peak_outstanding=0;
    std::uint64_t slot_waits=0,drain_waits=0,device_idle_waits=0;
    bool presentation_fences=false;
    std::string presentation_retirement;
    std::uint64_t renderer_id=0,last_completed_submission_id=0;
};
struct SceneProductsDiagnostics {
    bool available=false,motion_available=false,history_valid=false;
    std::uint64_t motion_buffer_bytes=0,history_sequence=0;
    std::string history_reset_reason;
    std::vector<SceneProductSample> probes;
    std::vector<SceneProductWaterRay> water_rays;
    std::uint64_t normal_buffer_bytes=0;
    SceneDebugView view=SceneDebugView::color;
};
struct ReconstructionDiagnostics {
    ReconstructionMode mode=ReconstructionMode::none;
    bool active=false;
    std::uint32_t render_width=0,render_height=0,output_width=0,output_height=0;
    std::array<float,2> jitter_pixels{};
    bool history_reset=true;
    std::uint64_t history_sequence=0,logical_bytes=0;
    std::string reset_reason,sdk_version;
    TimingSummary gpu;
    std::uint64_t composition_mask_bytes=0;
};
// Exact immutable scene used by one renderer context. Observed receipts have
// zero frame/submission IDs. Submitted means accepted queue work; presented
// means frame() completed after a successful/suboptimal queue present. Neither
// means scan-out, display latency, GPU retirement or pixels physically visible.
struct SceneDrawableIdentity {
    std::string entity_id;
    std::uint64_t incarnation=0;
    friend bool operator==(const SceneDrawableIdentity&,const SceneDrawableIdentity&)=default;
};
struct RendererCameraDrawResult {
    std::optional<SceneLens> viewmodel_lens;
    std::vector<SceneDrawableIdentity> viewmodels,hidden;
    bool viewmodel_world_depth=false;
    friend bool operator==(const RendererCameraDrawResult&,const RendererCameraDrawResult&)=default;
};
struct RendererPoseDrawable {
    std::string entity_id;
    std::uint64_t incarnation=0;
    Matrix4 world=identity_matrix();
    friend bool operator==(const RendererPoseDrawable&,const RendererPoseDrawable&)=default;
};
struct RendererCameraPoseResult {
    Matrix4 camera_world=identity_matrix();
    std::vector<RendererPoseDrawable> viewmodels;
    friend bool operator==(const RendererCameraPoseResult&,const RendererCameraPoseResult&)=default;
};
struct RendererSceneResult {
    std::string world_id,camera_id,presentation_source_id;
    std::uint64_t authored_revision=0,presentation_generation=0,material_revision=0;
    std::uint64_t frame_sequence=0,submission_id=0;
    std::optional<RendererCameraDrawResult> camera_draw;
    std::optional<SceneLens> camera_lens;
    std::optional<RendererCameraPoseResult> camera_pose;
    std::optional<ViewmodelClearanceResult> viewmodel_clearance;
    friend bool operator==(const RendererSceneResult&,const RendererSceneResult&)=default;
};
inline bool same_renderer_snapshot(const RendererSceneResult& a,const RendererSceneResult& b) noexcept {
    return a.world_id==b.world_id && a.camera_id==b.camera_id && a.presentation_source_id==b.presentation_source_id &&
        a.authored_revision==b.authored_revision && a.presentation_generation==b.presentation_generation &&
        a.material_revision==b.material_revision && a.camera_draw==b.camera_draw && a.camera_lens==b.camera_lens && a.camera_pose==b.camera_pose &&
        a.viewmodel_clearance==b.viewmodel_clearance;
}
struct EnvironmentIblDiagnostics {
    bool enabled=false;
    std::uint32_t diffuse_size=0,specular_size=0,specular_levels=0,brdf_size=0;
    std::uint64_t texture_bytes=0,generation=0;
    double prepare_cpu_ms=0;
};
struct AtmosphereSkyDiagnostics {
    std::uint64_t density_generation=0,view_generation=0,texture_bytes=0;
    float observer_height_m=0;
    std::optional<std::array<double,3>> planet_center_m{};
};
struct ScreenReflectionsDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint64_t buffer_bytes=0;
};
struct ScreenContactShadowsDiagnostics {
    bool active=false;
    std::string_view reason;
    std::string light;
    std::uint32_t max_samples=0;
};
struct ScreenDiffuseBounceDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint64_t buffer_bytes=0;
    std::uint32_t rays=0,max_steps=0;
    DiffuseBounceResolution resolution=DiffuseBounceResolution::full;
    std::array<std::uint32_t,2> gather_extent{};
    std::uint64_t gather_bytes=0;
};
struct DepthOfFieldDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint64_t buffer_bytes=0;
    std::optional<TrackedFocus> tracking;
};
struct HeightFogDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint64_t buffer_bytes=0;
    std::uint32_t spot_lights=0;
};
struct WaterSolarScatteringDiagnostics {
    double strength;
    float sky_gain;
    double radiance_scale;
};
struct WaterFoamTransportDiagnostics {
    bool active=false;
    std::uint32_t covered_columns=0;
    bool sun_lighting=false;
};
struct WaterContinuousSurfaceDiagnostics {
    bool active=false;
    double max_stage_step_m=0;
    std::uint32_t columns=0;
    std::optional<double> camera_fitted_surface_m{},camera_hydraulic_stage_m{};
};
struct WaterOpticsDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint32_t columns=0;
    double camera_submersion_m=0;
    bool refraction=false;
    double caustics_strength=0;
    std::string_view caustics_reason;
    std::optional<WaterShoreFoam> shore_foam;
    bool shore_foam_sun=false;
    bool follow_terrain=false;
    bool sprites=false;
    bool surface_swell=false;
    bool surface_wakes=false;
    bool offshore=false;
    std::uint32_t offshore_swell_layers=0;
    std::uint32_t reservoir_volumes=0;
    std::uint32_t falling_sheets=0;
    std::uint32_t aerated_sheets=0;
    bool aerated_sheets_sun=false;
    std::uint32_t impact_foam_patches=0;
    std::optional<WaterSwellVariation> swell_variation{};
    std::optional<double> reflection_roughness{};
    bool rough_reflection_active=false;
    std::optional<std::string_view> atmosphere_reflection_reason{};
    std::optional<WaterSolarScatteringDiagnostics> solar_scattering{};
    double sun_shafts_strength=0;
    std::string_view sun_shafts_reason{};
    std::optional<WaterFoamTransportDiagnostics> foam_transport{};
    std::optional<WaterFoamSurface> foam_surface{};
    std::optional<WaterContinuousSurfaceDiagnostics> continuous_surface{};
    bool screen_space_underwater_tir=false;
    std::optional<std::uint64_t> foam_bathymetry_bytes{};
};
struct AerialPerspectiveDiagnostics {
    bool active=false;
    std::string_view reason;
    std::uint64_t table_bytes=0;
    float max_distance_m=0;
};
struct CloudDiagnostics {
    bool active=false;
    std::string reason;
    std::uint64_t noise_bytes=0,view_bytes=0,world_milliseconds=0;
    std::string depth_reason{};
    std::uint64_t depth_prefix_bytes=0;
};
struct CloudShadowDiagnostics {
    bool active=false;
    std::string reason;
    std::uint64_t texture_bytes=0,generation=0;
    std::string light;
};
struct AutoExposureDiagnostics {
    bool history_reset=false;
    float seconds=0;
    std::uint32_t samples=0;
    // Adapted stops, target stops, metered log2 luminance, and multiplier.
    std::optional<std::array<float,4>> measured;
};
struct VulkanPipelineCacheDiagnostics {
    std::string_view seed_status;
    std::string key;
    std::uint64_t seed_bytes=0,startup_ns=0;
};
struct RenderDiagnostics {
    std::optional<VulkanPipelineCacheDiagnostics> vulkan_pipeline_cache;
    gpu_memory::Diagnostics memory_budget;
    bool deferred=false;
    std::uint64_t deferred_buffer_bytes=0;
    TimingSummary deferred_lighting_gpu;
    AmbientOcclusionOptions ambient_occlusion;
    std::uint64_t ambient_occlusion_buffer_bytes=0;
    TimingSummary ambient_occlusion_gpu,ambient_occlusion_filter_gpu;
    ReconstructionDiagnostics reconstruction;
    SceneProductsDiagnostics scene_products;
    bool culling=true,draw_instancing=true,profile_requested=false,gpu_timestamps=false;
    bool material_displacement_supported=false;
    bool bc7_srgb_supported=false;
    std::uint32_t timestamp_valid_bits=0;double timestamp_period_ns=0;
    std::uint64_t completed_submissions=0,gpu_samples_dropped=0;
    std::string gpu_timing_detail="Profiling not requested.";
    DrawCounts last_draws;
    LightAssignmentDiagnostics light_assignment;
    FrameExecutionDiagnostics frame_execution;
    TimingSummary prepare_cpu,record_cpu,render_call_cpu,completion_wait_cpu,skinning_gpu,light_assignment_gpu,shadow_gpu,opaque_gpu,post_gpu,total_gpu;
    ShadowFilter shadow_filter = ShadowFilter::pcf3_point;
    // Configured directional contact-filter bounds; zero for retained PCF modes.
    std::uint32_t shadow_blocker_samples=0,shadow_filter_samples=0,shadow_max_comparisons=0;
    double shadow_max_radius_texels=0,shadow_guard_texels=0;
    std::optional<EnvironmentIblDiagnostics> environment_ibl;
    std::optional<AtmosphereSkyDiagnostics> atmosphere_sky;
    std::optional<ScreenReflectionsDiagnostics> screen_reflections;
    std::optional<ScreenContactShadowsDiagnostics> screen_contact_shadows;
    std::optional<ScreenDiffuseBounceDiagnostics> screen_diffuse_bounce;
    TimingSummary screen_diffuse_bounce_gpu, screen_diffuse_gather_gpu, screen_diffuse_resolve_gpu;
    TimingSummary screen_reflections_gpu;
    std::optional<HeightFogDiagnostics> height_fog;
    std::optional<DepthOfFieldDiagnostics> depth_of_field;
    std::optional<WaterOpticsDiagnostics> water_optics;
    std::optional<AerialPerspectiveDiagnostics> aerial_perspective;
    std::optional<CloudDiagnostics> volumetric_clouds;
    std::optional<CloudShadowDiagnostics> cloud_shadows;
    TimingSummary height_fog_gpu;
    TimingSummary aerial_table_gpu,world_media_composite_gpu;
    std::uint64_t world_media_samples_dropped=0;
    TimingSummary volumetric_clouds_gpu;
    TimingSummary cloud_shadow_gpu;
    std::optional<RendererSceneResult> scene_observed,scene_submitted,scene_presented;
    std::optional<ViewmodelDiagnostics> viewmodel;
    std::uint64_t fxaa_buffer_bytes=0;
    std::optional<AutoExposureDiagnostics> auto_exposure;
    bool gpu_visibility_requested=false,gpu_visibility_supported=false;
};

struct RenderReport {
    bool available = true;
    bool success = false;
    bool hardware = false;
    bool capture_written = false;
    std::uint32_t frames_presented = 0;
    std::uint32_t width = 0;
    std::uint32_t height = 0;
    std::uint32_t validation_errors = 0;
    std::uint32_t samples = 1;
    std::string gpu_name;
    std::string detail;
    RenderDiagnostics diagnostics;
};

struct Reply {
    int exit_code = 0;
    std::string json;
};

HostInfo inspect_host();
GraphicsProbe inspect_vulkan();
RenderReport run_render_smoke(const RenderOptions& options);
Reply render_smoke(const RenderOptions& options);
Reply capabilities();
Reply doctor(DoctorOptions options);
Reply schema(std::string_view command);
Reply version();
Reply help();
Reply usage_error(std::string_view detail);

} // namespace poima
