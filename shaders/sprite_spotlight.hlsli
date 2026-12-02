// SPDX-License-Identifier: Apache-2.0
float sprite_spot_shadow(SceneLight light, float3 position) {
    const uint layer = (uint)light.shadow.x;
    if (light.shadow.y <= 0.0 || layer >= min(light_count.z, 16u)) return 1.0;
    const float4 clip = mul(shadows[layer].view_projection, float4(position, 1.0));
    if (clip.w <= 0.0) return 1.0;
    const float3 ndc = clip.xyz / clip.w;
    if (any(abs(ndc.xy) > 1.0) || ndc.z < 0.0 || ndc.z > 1.0) return 1.0;

    const int side = (int)light_count.y;
    const float2 uv = float2(ndc.x * 0.5 + 0.5, 0.5 - ndc.y * 0.5);
    const float2 texel = uv * side - 0.5;
    const int2 corner = int2(floor(texel));
    const int2 lo = clamp(corner, 0, side - 1);
    const int2 hi = clamp(corner + 1, 0, side - 1);
    const float2 f = frac(texel);
    const float receiver = ndc.z - light.shadow.z;
    const float a = receiver <= shadow_map.Load(int4(lo, layer, 0));
    const float b = receiver <= shadow_map.Load(int4(hi.x, lo.y, layer, 0));
    const float c = receiver <= shadow_map.Load(int4(lo.x, hi.y, layer, 0));
    const float d = receiver <= shadow_map.Load(int4(hi, layer, 0));
    return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
}

float3 sprite_spotlight(SceneLight light, float3 position) {
    // Match the existing spot cone and range. Use an isotropic sprite response.
    const float3 from_light = position - light.position_kind.xyz;
    const float distance_squared = dot(from_light, from_light);
    const float3 direction = from_light * rsqrt(max(distance_squared, 1e-12));
    const float cone = saturate((dot(direction, light.direction_range.xyz) - light.cone.y) /
        max(light.cone.x - light.cone.y, 1e-7));
    const float radius = light.direction_range.w;
    if (cone <= 0.0 || (radius > 0.0 && distance_squared >= radius * radius)) return 0.0;

    const float ratio = radius > 0.0 ? distance_squared / (radius * radius) : 0.0;
    const float attenuation = cone * cone * saturate(1.0 - ratio * ratio) / max(distance_squared, 0.0001);
    const float3 incident = light.color_intensity.rgb * light.color_intensity.w * attenuation;
    return min(incident, 16.0) * sprite_spot_shadow(light, position);
}
