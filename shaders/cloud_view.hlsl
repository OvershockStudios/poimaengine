// SPDX-License-Identifier: Apache-2.0
#include "scene_frame.hlsli"
#include "atmosphere_lookup.hlsli"
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
#include "cloud_view_interval.hlsli"
#endif

Texture2DArray<float4> cloud_noise : register(t0);
Texture2D<float4> atmosphere_density : register(t1);
SamplerState cloud_sampler : register(s0);
SamplerState atmosphere_sampler : register(s1);
[[vk::image_format("rgba16f")]] RWTexture2D<float4> cloud_view : register(u0);
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
[[vk::image_format("rgba16f")]] RWTexture2DArray<float4> cloud_prefix : register(u1);
#endif

struct CloudConstants {
    float4 profile; // Base and thickness in km, coverage, extinction per km.
    float4 origin;  // Advected world XZ, camera altitude in km, aerosol strength.
    float4 sun;     // Unit vector toward the sun, atmospheric radiance gain.
    float4 tint;    // Solar chromaticity.
};
[[vk::push_constant]] ConstantBuffer<CloudConstants> clouds;

static const uint2 cloud_view_size = uint2(192, 108);
#if !defined(POIMA_CLOUD_DEPTH_PREFIX)
static const float cloud_max_distance = 48.0;
static const uint cloud_view_steps = 24;
#endif
static const uint cloud_light_steps = 3;

#include "cloud_density.hlsli"

#if !defined(POIMA_CLOUD_DEPTH_PREFIX)
float2 cloud_interval(float origin_y, float ray_up) {
    const float bottom = clouds.profile.x;
    const float top = bottom + clouds.profile.y;
    if (abs(ray_up) <= 1e-5) {
        return origin_y > bottom && origin_y < top ? float2(0.0, cloud_max_distance) : 0.0;
    }
    const float2 ends = (float2(bottom, top) - origin_y) / ray_up;
    return float2(max(0.0, min(ends.x, ends.y)), min(max(ends.x, ends.y), cloud_max_distance));
}
#endif

float cloud_phase(float cosine, float g) {
    const float denominator = 1.0 + g * g - 2.0 * g * cosine;
    return (1.0 - g * g) / (4.0 * atmosphere_pi * denominator * sqrt(denominator));
}

float cloud_sun_visibility(float3 position) {
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
    const float exit_distance = cloud_layer_interval(position.y, clouds.sun.y, clouds.profile.xy).y;
#else
    const float exit_distance = cloud_interval(position.y, clouds.sun.y).y;
#endif
    const float step_km = min(8.0, max(0.0, exit_distance)) / float(cloud_light_steps);
    float column = 0.0;
    [unroll] for (uint sample_index = 0; sample_index < cloud_light_steps; ++sample_index) {
        const float3 light_point = position + clouds.sun.xyz * ((float(sample_index) + 0.5) * step_km);
        column += cloud_density(light_point);
    }
    return exp(-column * clouds.profile.w * step_km);
}

[numthreads(8, 8, 1)]
void compute_main(uint3 thread : SV_DispatchThreadID) {
    const uint2 pixel = thread.xy;
    if (any(pixel >= cloud_view_size)) return;
    const float4 clear_air = float4(0.0, 0.0, 0.0, 1.0);
    const float2 uv = (float2(pixel) + 0.5) / float2(cloud_view_size);
    const float2 ndc = float2(2.0 * uv.x - 1.0, 1.0 - 2.0 * uv.y);
    const float3 ray = normalize(temporal_forward.xyz + ndc.x * temporal_right.xyz * temporal_right.w
                               + ndc.y * temporal_up.xyz * temporal_up.w);
    const float3 eye = clouds.origin.xzy;
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
    const float2 interval = cloud_visible_interval(eye.y, ray.y, clouds.profile.xy);
#else
    float2 interval = cloud_interval(eye.y, ray.y);
    interval.y = min(interval.y, atmosphere_distance_to_boundary(clamp(eye.y, 0.0, 20.0), ray.y));
#endif
    if (interval.y <= interval.x || clouds.profile.z == 0.0 || clouds.profile.w == 0.0) {
        cloud_view[pixel] = clear_air;
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
        [loop] for (uint i = 0; i < cloud_view_steps; ++i) cloud_prefix[uint3(pixel, i)] = clear_air;
#endif
        return;
    }

    const float mu = clamp(dot(ray, clouds.sun.xyz), -1.0, 1.0);
    const float phase = 0.76 * cloud_phase(mu, 0.58) + 0.24 * cloud_phase(mu, -0.18);
    const float daylight = smoothstep(-0.12, 0.12, clouds.sun.y);
    const float3 ambient = clouds.sun.w * (0.004 + 0.060 * daylight) * float3(0.73, 0.84, 1.0);
#if !defined(POIMA_CLOUD_DEPTH_PREFIX)
    const float step_km = (interval.y - interval.x) / float(cloud_view_steps);
#endif
    float3 radiance = 0.0;
    float transmission = 1.0;
    [loop] for (uint sample_index = 0; sample_index < cloud_view_steps; ++sample_index) {
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
        const float first = float(sample_index) / float(cloud_view_steps);
        const float last = float(sample_index + 1u) / float(cloud_view_steps);
        // Resolve near volume detail while preserving the distance bound.
        const float a = lerp(interval.x, interval.y, first * first);
        const float b = lerp(interval.x, interval.y, last * last);
        const float distance_km = 0.5 * (a + b);
        const float step_km = b - a;
        if (transmission < 0.004) {
            cloud_prefix[uint3(pixel, sample_index)] = float4(clamp(radiance, 0.0, 65504.0), saturate(transmission));
            continue;
        }
#else
        const float distance_km = interval.x + (float(sample_index) + 0.5) * step_km;
#endif
        const float3 position = eye + distance_km * ray;
        const float fade = 1.0 - smoothstep(36.0, cloud_max_distance, distance_km);
        const float density = cloud_density(position) * fade;
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
        if (density == 0.0) {
            cloud_prefix[uint3(pixel, sample_index)] = float4(clamp(radiance, 0.0, 65504.0), saturate(transmission));
            continue;
        }
#else
        if (density == 0.0) continue;
#endif

        const float3 solar = atmosphere_sun_transmittance(atmosphere_density, atmosphere_sampler,
            position.y, clouds.sun.y, clouds.origin.w) * clouds.tint.rgb * clouds.sun.w;
        float3 source = ambient;
        if (any(solar > 0.0)) source += solar * (cloud_sun_visibility(position) * phase);
        const float segment_transmission = exp(-density * clouds.profile.w * step_km);
        radiance += transmission * (1.0 - segment_transmission) * source;
        transmission *= segment_transmission;
#if defined(POIMA_CLOUD_DEPTH_PREFIX)
        cloud_prefix[uint3(pixel, sample_index)] = float4(clamp(radiance, 0.0, 65504.0), saturate(transmission));
#else
        if (transmission < 0.004) break;
#endif
    }
    cloud_view[pixel] = float4(clamp(radiance, 0.0, 65504.0), saturate(transmission));
}
