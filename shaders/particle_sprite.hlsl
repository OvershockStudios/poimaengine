// SPDX-License-Identifier: Apache-2.0
struct GpuSprite {
    float3 center;
    uint size_or_phase;
    float4 linear_rgba;
    float3 fade_and_light_or_end;
    uint ribbon_opacity;
    uint4 texels_or_edge;
};
struct SpriteConstants {
    column_major float4x4 view_projection;
    float4 right_and_near;
    float4 up_and_far;
    uint4 first_and_reserved;
};
[[vk::push_constant]] ConstantBuffer<SpriteConstants> sprite_constants;
StructuredBuffer<GpuSprite> sprites : register(t0, space0);
Texture2D<float> opaque_depth : register(t1, space0);
Texture2D<float4> sprite_atlas : register(t2, space0);

#ifdef POIMA_PARTICLE_SPRITE_WATER
#include "scene_frame.hlsli"
#include "world_media_view.hlsli"
Texture2DArray<float> shadow_map : register(t5);
#define POIMA_WATER_STRAIGHT_SURFACE 1
#include "water_optics.hlsli"
#endif

#ifdef POIMA_PARTICLE_SPRITE_SPOT
#include "scene_frame.hlsli"
Texture2DArray<float> shadow_map : register(t5);
#include "sprite_spotlight.hlsli"
#endif

struct SpriteVertex {
    float4 position : SV_Position;
    float2 uv : TEXCOORD0;
    nointerpolation float4 linear_rgba : COLOR0;
    nointerpolation float depth_fade_m : TEXCOORD1;
    nointerpolation float view_distance_m : TEXCOORD2;
    nointerpolation uint4 texel_rect : TEXCOORD3;
    float ribbon_opacity : TEXCOORD4;
    nointerpolation float ribbon : TEXCOORD5;
};
SpriteVertex vertex_main(uint vertex : SV_VertexID, uint instance : SV_InstanceID) {
    const float2 corners[6] = {
        float2(0, 0), float2(1, 0), float2(1, 1),
        float2(0, 0), float2(1, 1), float2(0, 1)
    };
    const GpuSprite sprite = sprites[sprite_constants.first_and_reserved.x + instance];
    SpriteVertex output;
    output.uv = corners[vertex];
    output.linear_rgba = sprite.linear_rgba;
    output.ribbon = (sprite.size_or_phase & 0x80000000u) != 0 ? 1.0 : 0.0;
    [branch] if (output.ribbon > 0.0) {
        const uint endpoint = uint(output.uv.y);
        const uint shift = endpoint * 16u;
        const uint edge = endpoint * 2u;
        const float2 side = asfloat(uint2(sprite.texels_or_edge[edge], sprite.texels_or_edge[edge + 1u]));
        const float3 center = endpoint == 0 ? sprite.center : sprite.fade_and_light_or_end;
        const float3 offset = sprite_constants.right_and_near.xyz * side.x + sprite_constants.up_and_far.xyz * side.y;
        // Endpoints are submitted relative to the camera. Apply rotation and
        // projection without the world translation, then restore lens Z bias.
        const float3 relative = center + (2.0 * output.uv.x - 1.0) * offset;
        output.position = mul(sprite_constants.view_projection, float4(relative, 0));
        output.position.z += asfloat(sprite_constants.first_and_reserved.w);
        output.ribbon_opacity = float((sprite.ribbon_opacity >> shift) & 0xffffu) * (1.0 / 65535.0);
        output.uv.y = float((sprite.size_or_phase >> shift) & 0x7fffu) * (1.0 / 32767.0);
        output.depth_fade_m = sprite.linear_rgba.a;
        output.view_distance_m = 0.0;
        output.texel_rect = uint4(0, 0, 0, 0);
    } else {
        const float2 offset = float2(output.uv.x - .5, .5 - output.uv.y) * asfloat(sprite.size_or_phase);
        const float3 world = sprite.center + sprite_constants.right_and_near.xyz * offset.x
            + sprite_constants.up_and_far.xyz * offset.y;
        output.position = mul(sprite_constants.view_projection, float4(world, 1));
#ifdef POIMA_PARTICLE_SPRITE_SPOT
        const uint ordinal = (uint)sprite.fade_and_light_or_end.z;
        [branch] if (ordinal > 0u && ordinal <= light_count.x && sprite.fade_and_light_or_end.y > 0.0) {
            const SceneLight light = lights[ordinal - 1u];
            if (light.position_kind.w == 2.0) {
                output.linear_rgba.rgb *= 1.0 + sprite.fade_and_light_or_end.y * sprite_spotlight(light,sprite.center);
            }
        }
#endif
        output.depth_fade_m = sprite.fade_and_light_or_end.x;
        // Keep the single camera-aligned depth through rasterization.
        output.view_distance_m = mul(sprite_constants.view_projection, float4(sprite.center, 1)).w;
        output.texel_rect = sprite.texels_or_edge;
        output.ribbon_opacity = 0.0;
    }
#ifdef POIMA_PARTICLE_SPRITE_TEMPORAL
    output.position.xy += asfloat(sprite_constants.first_and_reserved.yz) * output.position.w;
#endif
    return output;
}

float positive_view_depth(float depth) {
    const float near_plane = sprite_constants.right_and_near.w;
    const float far_plane = sprite_constants.up_and_far.w;
    return near_plane / ((1 - depth) + depth * (near_plane / far_plane));
}

float4 load_premultiplied(int2 texel) {
    // The image view decodes sRGB RGB when declared by the imported image.
    const float4 rgba = sprite_atlas.Load(int3(texel, 0));
    return float4(rgba.rgb * rgba.a, rgba.a);
}

float4 sample_sprite(float2 uv, uint4 rect) {
    const int2 origin = int2(rect.xy);
    const int2 extent = int2(rect.zw);
    const float2 texel = uv * float2(extent) - .5;
    const float2 base = floor(texel);
    const int2 low = origin + clamp(int2(base), int2(0, 0), extent - 1);
    const int2 high = origin + clamp(int2(base) + 1, int2(0, 0), extent - 1);
    // Interpolate after premultiplication so transparent texel RGB stays hidden.
    const float2 weight = texel - base;
    const float4 top = lerp(load_premultiplied(low), load_premultiplied(int2(high.x, low.y)), weight.x);
    const float4 bottom = lerp(load_premultiplied(int2(low.x, high.y)), load_premultiplied(high), weight.x);
    return lerp(top, bottom, weight.y);
}

float4 particle_color(SpriteVertex input) {
    const float view_distance = input.ribbon > 0.0 ? rcp(input.position.w) : input.view_distance_m;
    const float opaque = opaque_depth.Load(int3(int2(input.position.xy), 0));
    float visibility = 1;
    if (opaque < 1) {
        const float gap = positive_view_depth(opaque) - view_distance;
        if (gap <= 0) {
            discard;
            return 0;
        }
        if (input.depth_fade_m > 0) {
            visibility = saturate(gap / input.depth_fade_m);
        }
    }
    uint4 rect = input.texel_rect;
    float opacity = input.linear_rgba.a;
    [branch] if (input.ribbon > 0.0) {
        sprite_atlas.GetDimensions(rect.z, rect.w);
        opacity = input.ribbon_opacity;
    }
    const float4 sampled = sample_sprite(input.uv, rect);
    float4 color = sampled * float4(input.linear_rgba.rgb, 1) * (opacity * visibility);
#ifdef POIMA_PARTICLE_SPRITE_WATER
    [branch] if (color.a > 0.0) {
        const float2 uv = (input.position.xy - cluster_viewport.xy - temporal_jitter.xy) / cluster_viewport.zw;
        float ray_scale;
        const float3 ray = world_media_ray(uv,ray_scale);
        const float distance = view_distance * ray_scale;
        const WaterPath path = trace_water_columns(sprite_water,sprite_water.camera_cell_size.xyz,ray,distance,true);
        if (path.length_m > 0.0 || path.interface_m >= 0.0) {
            // Both sides of an alpha blend carry the same foreground water.
            // Apply its transfer and surface lighting before premultiplication.
            color.rgb = color.a * compose_water_path(sprite_water,color.rgb / color.a,ray,path,0);
        }
    }
#endif
    return color;
}

#ifdef POIMA_PARTICLE_SPRITE_TEMPORAL
struct ParticleOutput {
    float4 color : SV_Target0;
    float4 coverage : SV_Target1;
};

ParticleOutput pixel_main(SpriteVertex input) {
    ParticleOutput output;
    output.color = particle_color(input);
    // R receives source opacity. The same source alpha drives both attachments'
    // destination factors, accumulating the union of overlapping coverage.
    output.coverage = output.color.aaaa;
    return output;
}
#else
float4 pixel_main(SpriteVertex input) : SV_Target0 {
    return particle_color(input);
}
#endif
