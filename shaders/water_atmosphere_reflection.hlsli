// SPDX-License-Identifier: Apache-2.0
#include "atmosphere_lookup.hlsli"

Texture2D<float4> water_atmosphere_view : register(t12);

float3 water_clear_sky_radiance(float3 direction) {
    const float blend = pow(saturate(abs(direction.y)), water_sky_horizon.w);
    float3 color = lerp(water_sky_horizon.xyz,
        direction.y >= 0 ? water_sky_zenith.xyz : water_sky_ground.xyz, blend);
    const float2 uv = atmosphere_view_lookup(direction, water_sky_direction.xyz);
    color += water_atmosphere_view.SampleLevel(water_sampler, uv, 0).rgb * water_sky_scattering.xyz;
    return color;
}

float3 water_prefiltered_clear_sky(float3 direction, float roughness) {
    // Same N=V assumption as a prefiltered environment cube. Pair the
    // azimuths at each of four GGX quantiles so the tap pattern is symmetric.
    const float alpha = roughness * roughness;
    if (roughness <= .08) return water_clear_sky_radiance(direction);

    // Rotate around the reflected direction without a basis switch near the
    // zenith. Evaluate the same expression through sin²(theta) below the
    // horizon to avoid 1 + direction.y losing precision near the nadir.
    const float2 horizontal = direction.xz;
    const float horizontal_squared = dot(horizontal, horizontal);
    float2 projection = float2(0, 0);
    if (direction.y >= 0)
        projection = horizontal * (horizontal.x / (1 + direction.y));
    else if (horizontal_squared > 1e-12)
        projection = horizontal * (horizontal.x * (1 - direction.y) / horizontal_squared);
    const float3 tangent = float3(1 - projection.x, -direction.x, -projection.y);
    const float3 bitangent = cross(direction, tangent);
    float3 weighted = 0;
    float total_weight = 0;
    [unroll] for (uint ring = 0; ring < 4; ++ring) {
        const float quantile = (float(ring) + .5) * .25;
        // Condition the GGX distribution on a positive N.L, which keeps
        // every quantile in the valid lobe even at roughness 1.
        const float t = quantile / (1 + alpha * alpha);
        const float slope_squared = alpha * alpha * t / (1 - t);
        const float cosine = (1 - slope_squared) / (1 + slope_squared);
        const float sine = sqrt(saturate(1 - cosine * cosine));
        const float angle = float(ring) * (atmosphere_pi / 8);
        float angle_sine, angle_cosine;
        sincos(angle, angle_sine, angle_cosine);
        const float3 x = sine * (tangent * angle_cosine + bitangent * angle_sine);
        const float3 y = sine * (bitangent * angle_cosine - tangent * angle_sine);
        const float3 center = direction * cosine;
        weighted += cosine * (water_clear_sky_radiance(center + x) +
            water_clear_sky_radiance(center - x) + water_clear_sky_radiance(center + y) +
            water_clear_sky_radiance(center - y));
        total_weight += 4 * cosine;
    }
    // Smooth the transition from the one-tap sharp path.
    const float filter_weight = smoothstep(.08, .16, roughness);
    return lerp(water_clear_sky_radiance(direction), weighted / total_weight, filter_weight);
}
