// SPDX-License-Identifier: Apache-2.0
Texture2D<float4> surface_buffer : register(t1);
Texture2D<float> scene_depth : register(t3);
#define POIMA_SCREEN_CONTACT_SHADOWS 1
Texture2D<uint4> correspondence_buffer : register(t2);
#include "deferred_geometry.hlsli"
#include "scene_surface.hlsli"
#if POIMA_SCENE_PRODUCTS
#include "scene_correspondence.hlsli"
#endif
Texture2D<float4> material_buffer : register(t0);
#if POIMA_AMBIENT_OCCLUSION
Texture2D<float> indirect_visibility : register(t4);
#endif
[[vk::image_format("rgba16f")]] RWTexture2D<float4> scene_hdr : register(u0);
#if POIMA_SCENE_PRODUCTS
[[vk::image_format("rgba16f")]] RWTexture2D<float4> shading_normal : register(u1);
[[vk::image_format("rg32f")]] RWTexture2D<float2> surface_motion : register(u2);
[[vk::image_format("r8")]] RWTexture2D<float> motion_valid : register(u3);
#endif
#if POIMA_REFLECTION_ROUGHNESS
[[vk::image_format("r16f")]] RWTexture2D<float> reflection_roughness : register(u4);
#endif
#if POIMA_DIFFUSE_DONOR
[[vk::image_format("rgba16f")]] RWTexture2D<float4> diffuse_donor : register(u5);
#endif
[numthreads(8,8,1)]
void compute_main(uint3 id : SV_DispatchThreadID) {
    uint width,height;scene_hdr.GetDimensions(width,height);
    if(any(id.xy>=uint2(width,height)))return;
    const float2 pixel=float2(id.xy)+.5;
    if(any(pixel<cluster_viewport.xy) || any(pixel>=cluster_viewport.xy+cluster_viewport.zw)) {
#if POIMA_DIFFUSE_DONOR
        diffuse_donor[id.xy]=0;
#endif
#if POIMA_REFLECTION_ROUGHNESS
        reflection_roughness[id.xy]=1;
#endif
        return;
    }
    const float4 surface=surface_buffer.Load(int3(id.xy,0));
    const uint flags=(uint)round(surface.w);
    if((flags&1u)==0) {
        // Clear/sky radiance is already initialized; only geometry has products.
#if POIMA_DIFFUSE_DONOR
        diffuse_donor[id.xy]=0;
#endif
#if POIMA_REFLECTION_ROUGHNESS
        reflection_roughness[id.xy]=1;
#endif
#if POIMA_SCENE_PRODUCTS
        shading_normal[id.xy]=0;surface_motion[id.xy]=0;motion_valid[id.xy]=0;
#endif
        return;
    }
    const float4 base=material_buffer.Load(int3(id.xy,0));
    const uint4 correspondence=correspondence_buffer.Load(int3(id.xy,0));
    // Each invocation reads and replaces only its own HDR pixel.
    const float4 emission=scene_hdr[id.xy];
    SceneSurface material;
    material.base=base.rgb;material.metallic=max(0,base.a);
    material.diffuse_transmission=max(0,-base.a);
    const bool normal_is_valid=(flags&8u)!=0;
    material.normal=normal_is_valid ? decode_normal(surface.xy) : float3(0,0,0);material.occlusion=surface.z;
    material.geometric_normal=normal_is_valid ? decode_normal(unpack_deferred_normal(correspondence.x)) : float3(0,0,0);
    material.emission=emission.rgb;material.roughness=emission.a;material.legacy=(flags&2u)!=0;material.receive_shadows=(flags&16u)==0;
#if POIMA_REFLECTION_ROUGHNESS
    reflection_roughness[id.xy]=normal_is_valid && !material.legacy && isfinite(material.roughness)
        ? saturate(material.roughness) : 1;
#endif
    const float reciprocal_view_depth=asfloat(correspondence.y);
    const bool precise_depth=isfinite(reciprocal_view_depth) && reciprocal_view_depth>0;
    float view_z;
    [branch] if(precise_depth) view_z=rcp(reciprocal_view_depth);
    else {
        const float depth=scene_depth.Load(int3(id.xy,0));
        const float near_plane=cluster_depth.z,far_plane=cluster_depth.w;
        view_z=near_plane/((1-depth)+depth*(near_plane/far_plane));
    }
    const float2 uv=(pixel-cluster_viewport.xy-temporal_jitter.xy)/cluster_viewport.zw;
    const float2 ndc=float2(uv.x*2-1,1-uv.y*2);
    const float3 ray=temporal_forward.xyz+ndc.x*temporal_right.xyz*temporal_right.w+ndc.y*temporal_up.xyz*temporal_up.w;
    const float3 world=camera.xyz+ray*view_z;
    float visibility=1;
#if POIMA_AMBIENT_OCCLUSION
    visibility=indirect_visibility.Load(int3(id.xy,0));
#endif
#if POIMA_DIFFUSE_DONOR
    float3 outgoing;
    scene_hdr[id.xy]=float4(shade_surface(material,world,pixel,visibility,outgoing),1);
    const float3 finite_outgoing=select(isnan(outgoing),0,clamp(outgoing,0,65504));
    diffuse_donor[id.xy]=float4(normal_is_valid ? finite_outgoing : 0,0);
#else
    scene_hdr[id.xy]=float4(shade_surface(material,world,pixel,visibility),1);
#endif
#if POIMA_SCENE_PRODUCTS
    shading_normal[id.xy]=float4(material.normal,normal_is_valid ? 1 : 0);
    surface_motion[id.xy]=asfloat(correspondence.zw);
    motion_valid[id.xy]=encode_correspondence(normal_is_valid && (flags&deferred_motion_valid)!=0,
        (flags&deferred_surface_marks_changed)!=0);
#endif
}
