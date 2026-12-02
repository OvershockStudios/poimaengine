// SPDX-License-Identifier: Apache-2.0
#include "scene_frame.hlsli"
#include "world_media_view.hlsli"

Texture2D<float4> surface_radiance : register(t0);
Texture2D<float> scene_depth : register(t1);
Texture2DArray<float> shadow_map : register(t5);
#include "water_optics.hlsli"

struct WaterRayRow {
    uint2 pixel;
    uint flags;
    uint interface_kind;
    float4 ray_and_limit;
    float4 depth_and_water;
};
StructuredBuffer<uint2> probe_pixels : register(t13);
RWStructuredBuffer<WaterRayRow> probe_rows : register(u0);

struct ProbeParameters {
    WaterConstants water;
    uint count;
    uint active;
    uint2 reserved;
};
[[vk::push_constant]] ConstantBuffer<ProbeParameters> parameters;

[numthreads(64, 1, 1)]
void compute_main(uint3 invocation : SV_DispatchThreadID) {
    if (invocation.x >= min(parameters.count, 64u)) return;
    WaterRayRow row = (WaterRayRow)0;
    row.pixel = probe_pixels[invocation.x];
    row.depth_and_water.z = -1.0;

    uint width, height;
    scene_depth.GetDimensions(width, height);
    if (any(row.pixel >= uint2(width, height))) {
        probe_rows[invocation.x] = row;
        return;
    }

    const float depth = scene_depth.Load(int3(row.pixel, 0));
    row.depth_and_water.x = depth;
    const float2 viewport_pixel = float2(row.pixel) + 0.5 - cluster_viewport.xy;
    if (!parameters.active || any(viewport_pixel < 0.0) || any(viewport_pixel >= cluster_viewport.zw)) {
        probe_rows[invocation.x] = row;
        return;
    }

    // Match the primary opaque/sky segment used by height_fog.hlsl.
    // The bent transmission ray and its screen-space acceptance are separate.
    const float2 uv = (viewport_pixel - temporal_jitter.xy) / cluster_viewport.zw;
    float ray_scale;
    const float3 ray = world_media_ray(uv, ray_scale);
    const float water_depth = saturate(depth);
    const float limit = ray_scale * cluster_depth.z /
        ((1.0 - water_depth) + water_depth * (cluster_depth.z / cluster_depth.w));
    const WaterPath path = trace_water_columns(parameters.water, parameters.water.camera_cell_size.xyz, ray, limit, true);

    row.flags = 1u;
    if (depth >= 0.0 && depth < 1.0) row.flags |= 2u;
    if (path.interface_m >= 0.0) {
        row.flags |= 4u;
        if (path.enters) row.flags |= 8u;
        row.interface_kind = path.sheet_side != 0 ? 4u :
                             path.reservoir_interface ? 3u :
                             path.offshore_interface ? 2u : 1u;
    }
    row.ray_and_limit = float4(ray, limit);
    row.depth_and_water = float4(depth, path.length_m, path.interface_m, path.water_before_interface_m);
    probe_rows[invocation.x] = row;
}
