// SPDX-License-Identifier: Apache-2.0
// Shared byte layout with FrameConstants/GpuLight/GpuShadow in render_smoke.cpp.
// Directional cone.z is tan(half emitter diameter); local-light cone.zw retain
// their existing distance/near values. Light/Shadow layouts are unchanged;
// Frame appends environment-lighting, water and cloud shadow parameters.
#include "water_constants.hlsli"

struct SceneLight { float4 position_kind;float4 direction_range;float4 color_intensity;float4 cone;float4 shadow; };
// splits.xy: camera cascade depths; zw: actual orthographic light-depth span
// and world metres per shadow texel (zero for local-light views).
struct ShadowView { column_major float4x4 view_projection;float4 splits; };
struct RoomIrradianceVolume {
    float4 minimum_strength;
    float4 maximum_fade;
    float4 irradiance[6];
};
cbuffer Frame : register(b1) {
    column_major float4x4 view_projection;
    float4 camera;
    float4 ambient_exposure;
    uint4 light_count;
    float4 camera_forward;
    ShadowView shadows[16];
    float4 cluster_viewport; // top-left in pixels, width, height
    float4 cluster_depth; // log2(near), logarithmic slice width, near, far
    uint4 cluster_grid; // x, y, z, enabled
    column_major float4x4 previous_view_projection;
    float4 temporal_jitter; // pixel raster displacement xy, enabled, sky enabled
    float4 temporal_right; // camera basis and tangent half FOV
    float4 temporal_up;
    float4 temporal_forward;
    float4 ibl_parameters; // enabled, diffuse gain, specular gain, maximum specular mip
    float4 water_ripple_shape; // X/Z direction, maximum slope, radians/metre
    float4 water_ripple_motion; // committed phases in radians for active directions
    float4 water_wave_shapes[3]; // Additional directions for layered water
    float4 cloud_shadow_geometry; // Advected camera X/Z in km, layer base Y and thickness in metres
    float4 cloud_shadow_controls; // Strength, one-based sun index, reserved, reserved
    float4 water_caustic_origin_size; // Committed grid origin XYZ, cell size
    float4 water_caustic_extinction_strength; // Water extinction per metre RGB, strength
    uint4 water_caustic_grid_light; // X and Z dimensions, one-based sun index, wave mode
    float4 water_shore_foam; // Depth limit, opacity, phase angle, one-based sun index
    WaterConstants sprite_water;
    float4 water_offshore; // One-based grid side, surface Y, floor Y, outward edge coordinate.
    float4 water_offshore_swell[4]; // Angular frequency X/Z, amplitude, phase.
    float3 water_swell_variation; // Inverse patch scale, phase gain, envelope gain.
    uint water_swell_seed;
    float4 water_reflection; // Reflection roughness, reflection enable, foam scale (m), foam density scale.
    float4 water_sun_shafts; // Single-scattering strength, one-based sun index, reserved.
    float4 screen_contact_shadows; // World length, view-Z thickness, strength, one-based light index.
    float4 material_filtering; // Geometric specular AA strength, reserved.
    float4 water_sky_direction; // World direction toward sun, active flag.
    float4 water_sky_scattering; // Atmosphere radiance RGB multiplier, unscaled IBL gain.
    float4 water_sky_zenith;
    float4 water_sky_horizon; // Gradient falloff in W.
    float4 water_sky_ground;
    uint4 irradiance_volume_count;
    RoomIrradianceVolume irradiance_volumes[4];
};
static const uint deferred_no_shadow_cast = 64u;
StructuredBuffer<SceneLight> lights : register(t6);
