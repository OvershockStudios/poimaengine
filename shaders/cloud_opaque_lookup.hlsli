// SPDX-License-Identifier: Apache-2.0
#include "atmosphere_lookup.hlsli"
#include "cloud_view_interval.hlsli"

Texture2DArray<float4> opaque_cloud_prefix : register(t4);
SamplerState opaque_cloud_sampler : register(s0);

float4 cloud_prefix_at(float2 uv, float3 ray, float opaque_distance_m, float3 layer_eye) {
    const float4 clear_air = float4(0.0, 0.0, 0.0, 1.0);
    const float2 interval = cloud_visible_interval(layer_eye.z, ray.y, layer_eye.xy);
    const float distance = opaque_distance_m * 0.001;
    // Evaluate the physical interval at the actual receiver, before sampling
    // the low-resolution table. A neighboring deeper path must not tint it.
    if (distance <= interval.x || interval.y <= interval.x) return clear_air;
    const float coordinate = sqrt(saturate((distance - interval.x) / (interval.y - interval.x))) *
        float(cloud_view_steps);
    const uint lower_count = min(uint(coordinate), cloud_view_steps - 1u);
    const float fraction = coordinate - float(lower_count);
    float4 before = clear_air;
    if (lower_count > 0u)
        before = opaque_cloud_prefix.SampleLevel(opaque_cloud_sampler, float3(uv, float(lower_count - 1u)), 0);
    const float4 after = opaque_cloud_prefix.SampleLevel(opaque_cloud_sampler, float3(uv, float(lower_count)), 0);
    // The integral assumes constant density and source radiance within each
    // segment. Interpolate its optical depth before interpolating its light.
    const float loss = max(0.0, before.a - after.a);
    const float transmission = loss > 1e-6 ? before.a *
        pow(max(after.a, 1e-6) / max(before.a, 1e-6), fraction) : lerp(before.a, after.a, fraction);
    const float weight = loss > 1e-6 ? saturate((before.a - transmission) / loss) : fraction;
    return float4(lerp(before.rgb, after.rgb, weight), transmission);
}
