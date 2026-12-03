// SPDX-License-Identifier: Apache-2.0
#include "water_ripple_normal.hlsli"
#include "water_bed.hlsli"
#include "water_swell_variation.hlsli"

StructuredBuffer<WaterColumn> water_columns : register(t7);
TextureCube<float4> water_environment : register(t8);
Texture2D<float2> water_brdf : register(t9);
SamplerState water_sampler : register(s1);
#include "water_atmosphere_reflection.hlsli"

// An axis-aligned segment of the ray. Small directions are parallel at the
// supported view distances. The upper edge belongs to the next interval.
bool clip_water_span(float origin, float direction, float low, float high,
                     inout float entry, inout float exit) {
    if (abs(direction) < 1e-8) return origin >= low && origin < high;
    const float first = (low - origin) / direction;
    const float second = (high - origin) / direction;
    entry = max(entry, min(first, second));
    exit = min(exit, max(first, second));
    return exit > entry;
}

float water_fresnel(float cosine, bool from_air) {
    const float index = 1.333;
    const float ratio = from_air ? 1.0 / index : index;
    const float sin_transmitted_sq = ratio * ratio * (1.0 - cosine * cosine);
    if (sin_transmitted_sq >= 1.0) return 1.0;
    const float transmitted = sqrt(1.0 - sin_transmitted_sq);
    const float s = (ratio * cosine - transmitted) / (ratio * cosine + transmitted);
    const float p = (cosine - ratio * transmitted) / (cosine + ratio * transmitted);
    return 0.5 * (s * s + p * p);
}

float water_interface_footprint(float distance, float ray_y) {
    return 2.0 * distance * max(temporal_right.w / cluster_viewport.z,
        temporal_up.w / cluster_viewport.w) / max(abs(ray_y), 0.03);
}

void projected_water_footprint(float3 ray, float distance, out float2 dx, out float2 dy) {
    // Derivative of the ray's X/Z intersection with the shared datum.
    // Cap the inverse at grazing angles where the linear footprint grows unbounded.
    const float view_depth=distance*dot(ray,temporal_forward.xyz);
    const float inv_y=(ray.y<0 ? -1.0 : 1.0)/max(abs(ray.y),.01);
    const float2 rise=ray.xz*inv_y;
    dx=(temporal_right.xz-rise*temporal_right.y)*(2.0*view_depth*temporal_right.w/cluster_viewport.z);
    dy=(temporal_up.xz-rise*temporal_up.y)*(2.0*view_depth*temporal_up.w/cluster_viewport.w);
}

float2 filtered_offshore_swell(float2 position, float2 dx, float2 dy, out float variance) {
    [branch] if (water_swell_variation.y>0.0) return varied_offshore_swell(position,dx,dy,variance);
    float2 gradient=0;
    variance=0.0;
    [unroll] for (uint i=0;i<4;++i) {
        const float4 wave=water_offshore_swell[i];
        const float footprint=length(float2(dot(wave.xy,dx),dot(wave.xy,dy)));
        const float coverage=1.0-smoothstep(.5,3.14159265,footprint);
        gradient+=wave.xy*(wave.z*coverage*cos(dot(position,wave.xy)-wave.w));
        variance+=.5*dot(wave.xy,wave.xy)*wave.z*wave.z*(1.0-coverage*coverage);
    }
    return gradient;
}

float3 water_interface_normal(WaterConstants water, float2 point_xz, float distance, float3 ray,
                              float ray_y, float2 geometry_gradient, out float variance) {
    const float mode = water.radiance_wave_mode.w;
    const bool shared_swell=water_offshore_swell[0].z>0.0;
    variance=0.0;
    if (mode==0.0 && !shared_swell) return normalize(float3(-geometry_gradient.x,1,-geometry_gradient.y));
    float2 dx,dz;
    float2 swell=geometry_gradient;
    [branch] if (shared_swell) {
        projected_water_footprint(ray,distance,dx,dz);
        // Both sides of the seam use the same spectrum, phase and filter.
        swell=filtered_offshore_swell(point_xz,dx,dz,variance);
    } else {
        const float footprint=water_interface_footprint(distance,ray_y);
        dx=float2(footprint,0);
        dz=float2(0,footprint);
    }
    if (mode==0.0) return normalize(float3(-swell.x,1,-swell.y));
    float ripple_variance;
    if (mode == 1.0) {
        const float3 ripple=water_ripple_normal(water_ripple_shape,water_ripple_motion.x,point_xz,dx,dz,ripple_variance);
        variance+=ripple_variance;
        if (!water_displaced(water)) return ripple;
        const float2 combined=swell-ripple.xz/ripple.y;
        return normalize(float3(-combined.x,1,-combined.y));
    }
    float2 gradient = water_wave_layer_gradient(water_ripple_shape, water_ripple_motion.x, point_xz, dx, dz,ripple_variance);
    variance+=ripple_variance;
    [unroll] for (uint i = 0; i < 3; ++i) {
        if (mode > float(i + 2)) {
            gradient += water_wave_layer_gradient(water_wave_shapes[i], water_ripple_motion[i + 1], point_xz, dx, dz,ripple_variance);
            variance+=ripple_variance;
        }
    }
    gradient+=swell;
    return normalize(float3(-gradient.x, 1.0, -gradient.y));
}

int2 water_grid_dimensions(WaterConstants water) {
    return int2(water.dimensions & 0x3fu, (water.dimensions >> 8u) & 0x3fu);
}

struct WaterPath {
    float length_m;
    float interface_m;
    float water_before_interface_m;
    float2 interface_gradient;
    bool enters;
    bool offshore_interface;
    bool reservoir_interface;
    float sheet_side;
    float2 sheet_ripple;
    float bubble_depth;
    float bubble_before_interface;
    float bubble_distance_weighted;
    float2 sun_span;
#if defined(POIMA_WATER_AIR_TRANSPORT)
    float2 wet_span;
#endif
};

void include_water_sun_span(inout WaterPath path,float entry,float exit) {
    if (water_sun_shafts.y>0 && exit>entry)
        path.sun_span=float2(min(path.sun_span.x,entry),max(path.sun_span.y,exit));
}

#if defined(POIMA_WATER_AIR_TRANSPORT)
void include_water_span(inout WaterPath path,float entry,float exit) {
    include_water_sun_span(path,entry,exit);
    if (exit>entry) path.wet_span=float2(min(path.wet_span.x,entry),max(path.wet_span.y,exit));
}
#else
#define include_water_span include_water_sun_span
#endif

#include "water_shore_trace.hlsli"

WaterPath trace_water_grid(WaterConstants water,float3 eye,float3 ray,float max_distance,bool find_interface) {
    WaterPath path={0,-1,0,float2(0,0),false,false,false,0,float2(0,0),0,0,0,float2(max_distance,0)
#if defined(POIMA_WATER_AIR_TRANSPORT)
        ,float2(max_distance,0)
#endif
    };
    const float size = water.camera_cell_size.w;
    const int2 dimensions = water_grid_dimensions(water);
    float entry = 0, exit = max_distance;
    if (!clip_water_span(eye.x, ray.x, 0, size * dimensions.x, entry, exit) ||
        !clip_water_span(eye.z, ray.z, 0, size * dimensions.y, entry, exit)) return path;

    const float2 direction = ray.xz;
    const int2 step = int2(direction.x < -1e-8 ? -1 : direction.x > 1e-8 ? 1 : 0,
                           direction.y < -1e-8 ? -1 : direction.y > 1e-8 ? 1 : 0);
    const float2 start = (eye.xz + direction * entry) / size;
    // Exact boundary hits enter the cell on the forward side of the ray.
    const int2 first = int2(step.x < 0 ? ceil(start.x) - 1.0 : floor(start.x),
                            step.y < 0 ? ceil(start.y) - 1.0 : floor(start.y));
    int2 cell = clamp(first, 0, dimensions - 1);
    const float2 edge = size * float2(cell + int2(step.x > 0 ? 1 : 0, step.y > 0 ? 1 : 0));
    const float2 stride = float2(step.x != 0 ? size / abs(direction.x) : 0,
                                 step.y != 0 ? size / abs(direction.y) : 0);
    float2 cross_at = float2(step.x != 0 ? (edge.x - eye.x) / direction.x : exit,
                             step.y != 0 ? (edge.y - eye.z) / direction.y : exit);
    // Each step moves at least one grid axis. A 32 by 32 grid needs at most 63 cells.
    [loop] for (uint i = 0; i < 63; ++i) {
        const float crossing = min(cross_at.x, cross_at.y);
        const float next = max(entry, min(exit, crossing));
        const WaterColumn surface = water_columns[cell.y * dimensions.x + cell.x];
        const float2 column=float2(surface.floor_m,surface.stage_m);
        bool coarse=!has_water_bed_fan(surface);
        bool fit=false;
        [branch] if (!coarse && next > entry) {
            const float2 y=eye.y+ray.y*float2(entry,next);
            const float low=min(y.x,y.y),high=max(y.x,y.y);
            const float4 corners=surface.corners;
            const float highest=max(column.x,max(max(corners.x,corners.y),max(corners.z,corners.w)));
            // Over a wet center all four wedges share one stage. A ray
            // already above the entire bed needs only the flat surface test.
            const bool connected=water_connected_surface(surface);
            coarse=!water_displaced(water) && !connected && column.y>column.x && low>=highest;
            if (!coarse) {
                const float lowest=min(column.x,min(min(corners.x,corners.y),min(corners.z,corners.w)));
                const float4 stages=surface.stages;
                const float4 swell=surface.swell_corners;
                const float lift=max(surface.swell_center_m,max(max(swell.x,swell.y),max(swell.z,swell.w)));
                float top=max(max(stages.x,stages.y),max(stages.z,stages.w))+lift;
                if (connected) top=max(lift,max(max(stages.x,stages.y),max(stages.z,stages.w)));
                fit=top>lowest && low<=top && high>=lowest;
            }
        }
        [branch] if (fit) {
            integrate_fitted_water(surface,eye,ray,eye.xz/size-float2(cell),direction/size,
                size,entry,next,max_distance,find_interface,path);
        } else if (coarse && column.y > column.x && next > entry) {
            float first_water = entry, last_water = next;
            if (clip_water_span(eye.y, ray.y, column.x, column.y, first_water, last_water)) {
                path.length_m += last_water - first_water;
                include_water_span(path,first_water,last_water);
            }
            if (find_interface && path.interface_m < 0.0 && abs(ray.y) >= 1e-8) {
                const float top = (column.y - eye.y) / ray.y;
                if (top >= entry && top <= next && top < max_distance) {
                    path.interface_m = top;
                    path.enters=ray.y<0.0;
                    path.water_before_interface_m = path.length_m - max(0.0, last_water - max(top, first_water));
                }
            }
        }
        if (next >= exit) break;
        const bool crosses_x = cross_at.x == crossing;
        const bool crosses_z = cross_at.y == crossing;
        if (crosses_x) { cell.x += step.x; cross_at.x += stride.x; }
        if (crosses_z) { cell.y += step.y; cross_at.y += stride.y; }
        if (any(cell < 0) || any(cell >= dimensions)) break;
        entry = next;
    }

    return path;
}

float2 offshore_outward() {
    const uint side=uint(water_offshore.x);
    if (side==1u) return float2(0,-1);
    if (side==2u) return float2(1,0);
    if (side==3u) return float2(0,1);
    return float2(-1,0);
}

bool offshore_contains(float2 position) {
    if (water_offshore.x==0.0) return false;
    const float distance=dot(position,offshore_outward())-water_offshore.w;
    return water_offshore.x==1.0 || water_offshore.x==4.0 ? distance>0.0 : distance>=0.0;
}

WaterPath trace_terrain_water(WaterConstants water,float3 eye,float3 ray,float max_distance,bool find_interface) {
    WaterPath local=trace_water_grid(water,eye,ray,max_distance,find_interface);
    [branch] if (water_offshore.x==0.0) return local;

    const float2 outward=offshore_outward();
    const float origin=dot(outward,eye.xz)-water_offshore.w;
    const float motion=dot(outward,ray.xz);
    float entry=0.0,exit=max_distance;
    const bool owns_edge=water_offshore.x==2.0 || water_offshore.x==3.0;
    if (!clip_above_water_plane(origin,motion,owns_edge,entry,exit)) return local;
    float underwater_entry=entry,underwater_exit=exit;
    const bool wet=clip_water_span(eye.y,ray.y,water_offshore.z,water_offshore.y,
        underwater_entry,underwater_exit);
    const float sea_length=wet ? underwater_exit-underwater_entry : 0.0;
    if (wet) include_water_span(local,underwater_entry,underwater_exit);
    if (find_interface && abs(ray.y)>=1e-8) {
        const float surface=(water_offshore.y-eye.y)/ray.y;
        if (surface>=entry && surface<=exit && surface<max_distance &&
            (local.interface_m<0.0 || surface<local.interface_m)) {
            const float sea_before=wet ? max(0.0,min(surface,underwater_exit)-underwater_entry) : 0.0;
            local.water_before_interface_m=sea_before+(motion>0.0 ? local.length_m : 0.0);
            local.interface_m=surface;
            local.interface_gradient=0.0;
            local.enters=ray.y<0.0;
            local.offshore_interface=true;
        }
    }
    if (local.interface_m>=0.0 && !local.offshore_interface && motion<0.0)
        local.water_before_interface_m+=sea_length;
    local.length_m+=sea_length;
    return local;
}

#include "water_reservoirs.hlsli"
#include "water_sheets.hlsli"
#ifndef POIMA_WATER_STRAIGHT_SURFACE
#include "water_refraction.hlsli"
#endif
#include "water_shore_foam.hlsli"
#include "water_sun_shafts.hlsli"

float3 water_medium(float3 leaving,float3 scattering,float3 water_depth,float3 bubbles,float bubble_depth) {
    [branch] if (bubble_depth>0) {
        const float3 optical_depth=water_depth+bubble_depth;
        const float3 source=lerp(scattering,bubbles,bubble_depth/optical_depth);
        return lerp(source,leaving,exp(-optical_depth));
    }
    return lerp(scattering,leaving,exp(-water_depth));
}

float3 sheet_bubble_radiance(WaterPath path,float3 origin,float3 ray,float3 fallback) {
    [branch] if (path.bubble_depth>0)
        return water_foam_radiance(origin+ray*(path.bubble_distance_weighted/path.bubble_depth));
    return fallback;
}

#if defined(POIMA_WATER_AIR_TRANSPORT)
struct WaterAirTransport {
    bool enabled;
    bool opaque_endpoint;
    float2 uv;
    float distance_m;
};

bool connected_water_span(WaterPath path) {
    if (path.length_m <= 0.0) return true;
    // Roundoff accumulates as a shallow ray clips many independently owned
    // wedges. Do not collapse an appreciable dry gap into the wet span.
    const float error=abs((path.wet_span.y-path.wet_span.x)-path.length_m);
    return error<=max(0.00002, 0.000004*path.wet_span.y);
}

float3 transport_dry_leg(float3 input_radiance, float3 origin, float3 ray, float2 active_span,
    float distance_before_ray, float2 uv, float2 lookup_span, bool opaque_endpoint);
#endif

#if defined(POIMA_WATER_AIR_TRANSPORT) && !defined(POIMA_WATER_STRAIGHT_SURFACE)
float3 water_tir_radiance(WaterConstants water, float3 interface_offset, float3 outgoing,
    float3 geometry_normal, float3 scattering, uint2 extent) {
    if (dot(geometry_normal,outgoing)>=-1e-5) return scattering;

    WaterRefractionHit hit;
    // The reflected direction stays in the incident medium. The same
    // perspective depth marcher must find a visible submerged opaque receiver.
    if (!water_screen_hit(water,interface_offset,outgoing,true,true,extent,hit)) return scattering;
    const float3 surface=water.camera_cell_size.xyz+interface_offset;
    // Only one continuously wet local leg is supported. A bed, shore or
    // displaced surface must not be crossed before the sampled receiver.
    const WaterPath leg=trace_water_grid(water,surface,outgoing,hit.distance_m,false);
    const float tolerance=max(.004,hit.distance_m*.00002);
    if (leg.wet_span.x>tolerance || hit.distance_m-leg.length_m>tolerance) return scattering;

    const float3 receiver=surface_radiance.Load(int3(hit.pixel,0)).rgb;
    float3 transported=water_medium(receiver,scattering,water.extinction_per_m*leg.length_m,scattering,0);
    [branch] if (water_sun_shafts.y>0.0)
        transported+=integrate_water_sun(water,surface,outgoing,leg.sun_span);
    return lerp(scattering,transported,hit.confidence);
}
#endif

float3 compose_water_path(WaterConstants water,float3 input_radiance,float3 ray,WaterPath path,uint2 extent
#if defined(POIMA_WATER_AIR_TRANSPORT)
    , WaterAirTransport air, out bool terminal_water_reflection
#endif
) {
#if defined(POIMA_WATER_AIR_TRANSPORT)
    terminal_water_reflection=false;
#endif
    const float3 eye = water.camera_cell_size.xyz;
    const float interface_at = path.interface_m;
    if (path.length_m == 0.0 && interface_at < 0.0) return input_radiance;
    const float3 scattering = water.radiance_wave_mode.xyz;
    const float3 bubbles=sheet_bubble_radiance(path,camera.xyz,ray,scattering);
#if defined(POIMA_WATER_AIR_TRANSPORT)
    if (air.enabled) {
        const float suffix_start=path.length_m>0.0 ? path.wet_span.y : max(0.0,interface_at);
        const float2 suffix=float2(suffix_start,air.distance_m);
        input_radiance=transport_dry_leg(input_radiance,camera.xyz,ray,suffix,0.0,air.uv,suffix,air.opaque_endpoint);
    }
#endif
    float3 color=water_medium(input_radiance,scattering,water.extinction_per_m*path.length_m,bubbles,path.bubble_depth);
    float3 shafts_before=0;
    [branch] if (water_sun_shafts.y>0 && path.sun_span.y>path.sun_span.x) {
        const float split=interface_at<0 ? path.sun_span.y : clamp(interface_at,path.sun_span.x,path.sun_span.y);
        shafts_before=integrate_water_sun(water,eye,ray,float2(path.sun_span.x,split));
        const float3 prefix=exp(-water.extinction_per_m*max(0.0,path.water_before_interface_m)-path.bubble_before_interface);
        color+=shafts_before+prefix*integrate_water_sun(water,eye,ray,float2(split,path.sun_span.y));
    }
    if (interface_at >= 0.0) {
        const bool from_air = path.enters;
        const float3 geometry_normal=normalize(float3(-path.interface_gradient.x,1,-path.interface_gradient.y));
        const float relative_y=water_displaced(water) ? dot(geometry_normal,ray) : ray.y;
        float slope_variance=0;
        float3 normal=geometry_normal;
        if (path.sheet_side!=0)
            normal=normalize(float3(-(path.interface_gradient+path.sheet_ripple).x,1,
                -(path.interface_gradient+path.sheet_ripple).y))*path.sheet_side;
        else if (!path.reservoir_interface)
            normal=water_interface_normal(water,eye.xz+interface_at*ray.xz,interface_at,ray,relative_y,path.interface_gradient,slope_variance);
        if (!from_air) normal = -normal;
        const float nv=saturate(-dot(normal,ray));
        float fresnel=water_fresnel(nv,from_air);
        float reflection_roughness=.08;
        [branch] if (from_air && water_reflection.y>0.0) {
            // Add the slope energy removed by the footprint to the authored
            // GGX width. The existing split-sum table uses perceptual roughness.
            const float alpha=water_reflection.x*water_reflection.x;
            reflection_roughness=sqrt(sqrt(saturate(alpha*alpha+slope_variance)));
            const float f0=(1.333-1.0)/(1.333+1.0);
            const float2 response=water_brdf.SampleLevel(water_sampler,float2(nv,reflection_roughness),0);
            fresnel=saturate(f0*f0*response.x+response.y);
        }
        const float before_m = max(path.water_before_interface_m, 0.0);
#if defined(POIMA_WATER_AIR_TRANSPORT)
        // A fully reflected sightline ends at the exit. A later dry gap and
        // wet span on the discarded primary ray cannot add air over it.
        terminal_water_reflection=!from_air && fresnel==1.0 &&
            path.sheet_side==0 && !path.reservoir_interface && !path.offshore_interface &&
            path.wet_span.x<=.002 && abs(before_m-interface_at)<=.004;
#endif
#ifndef POIMA_WATER_STRAIGHT_SURFACE
        [branch] if (path.sheet_side==0 && (water.dimensions & (1u << 16u)) != 0u && fresnel < 0.999) {
            const float3 transmitted = refract(ray, normal, from_air ? 1.0 / 1.333 : 1.333);
            // A shading normal may tilt the bent ray beyond the actual flat
            // boundary. Such a ray cannot enter the selected outgoing medium.
            const float transmitted_side=water_displaced(water) ? dot(geometry_normal,transmitted) : transmitted.y;
            if (from_air ? transmitted_side < -1e-5 : transmitted_side > 1e-5) {
                WaterRefractionHit hit;
                const float3 offset = interface_at * ray;
                if (water_refraction_hit(water, offset, transmitted, from_air, extent, hit)) {
                    const WaterPath bent = trace_water_columns(water, eye + offset, transmitted, hit.distance_m, false);
                    const float tolerance = clamp(water.camera_cell_size.w * .03, .015, .06);
                    const float wrong_medium_m = from_air ? hit.distance_m - bent.length_m : bent.length_m;
                    if (wrong_medium_m <= tolerance) {
                        float3 bent_radiance = surface_radiance.Load(int3(hit.pixel, 0)).rgb;
#if defined(POIMA_WATER_AIR_TRANSPORT)
                        if (air.enabled && !from_air && connected_water_span(bent)) {
                            const float2 hit_uv=(float2(hit.pixel)+0.5-cluster_viewport.xy-temporal_jitter.xy)/cluster_viewport.zw;
                            const float3 hit_offset=offset+transmitted*hit.distance_m;
                            // Sample the cumulative atmosphere at the selected
                            // endpoint's view direction. Integrate height fog
                            // on the actual outgoing ray in world coordinates.
                            const float2 from_to=float2(bent.length_m>0.0 ? bent.wet_span.y : 0.0, hit.distance_m);
                            const float2 lookup=length(hit_offset)-hit.distance_m+from_to;
                            bent_radiance=transport_dry_leg(bent_radiance,camera.xyz+offset,transmitted,
                                from_to,interface_at,hit_uv,max(lookup,0.0),true);
                        }
#endif
                        const float3 bent_bubbles=sheet_bubble_radiance(bent,camera.xyz+offset,transmitted,scattering);
                        const float bubble_depth=path.bubble_before_interface+bent.bubble_depth;
                        const float3 mixed_bubbles=bubble_depth>0 ?
                            (path.bubble_before_interface*bubbles+bent.bubble_depth*bent_bubbles)/bubble_depth : scattering;
                        float3 bent_color=water_medium(bent_radiance,scattering,
                            water.extinction_per_m*(before_m+bent.length_m),mixed_bubbles,bubble_depth);
                        [branch] if (water_sun_shafts.y>0)
                            bent_color+=shafts_before+exp(-water.extinction_per_m*before_m-path.bubble_before_interface)*
                                integrate_water_sun(water,eye+offset,transmitted,bent.sun_span);
                        color=lerp(color,bent_color,hit.confidence);
                    }
                }
            }
        }
#endif
        float3 reflection = scattering;
        if (from_air) {
            reflection = ambient_exposure.rgb;
            [branch] if (water_sky_direction.w > 0.0) {
                reflection = water_sky_scattering.w > 0.0 ? water_prefiltered_clear_sky(
                    reflect(ray, normal), reflection_roughness) * water_sky_scattering.w : 0.0;
            } else if (ibl_parameters.x > 0.0)
                reflection = water_environment.SampleLevel(water_sampler, reflect(ray, normal), reflection_roughness * ibl_parameters.w).rgb *
                    ibl_parameters.z;
        }
#if defined(POIMA_WATER_AIR_TRANSPORT) && !defined(POIMA_WATER_STRAIGHT_SURFACE)
        else if (water_underwater_tir(water) && path.sheet_side==0 && !path.reservoir_interface &&
                 !path.offshore_interface && interface_at>.002 &&
                 path.wet_span.x<=.002 && abs(before_m-interface_at)<=.004 &&
                 1.333*1.333*(1.0-nv*nv)>=1.0) {
            reflection=water_tir_radiance(water,interface_at*ray,reflect(ray,normal),geometry_normal,
                scattering,extent);
        }
#endif
        const float3 before = water.extinction_per_m * before_m;
        color=lerp(color,water_medium(reflection,scattering,before,bubbles,path.bubble_before_interface)+shafts_before,fresnel);
        const bool transport_foam = water_foam_transported(water);
        [branch] if ((water_shore_foam.y > 0.0 || transport_foam) && !path.offshore_interface && !path.reservoir_interface &&
            path.sheet_side==0 && (from_air || before_m>0.0)) {
            const float3 offset = interface_at * ray;
            const float3 surface = eye + offset;
            float coverage = 0.0;
            [branch] if (water_shore_foam.y > 0.0)
                coverage = shore_foam_coverage(water, surface, water_interface_footprint(interface_at, relative_y));
            [branch] if (transport_foam) {
                float flow_bias;
                float transport=transported_foam_coverage(water,surface,flow_bias);
                [branch] if (water_reflection.w>0.0 && transport>0.0)
                    transport=patterned_transport_foam(water,surface,transport,water_interface_footprint(interface_at,relative_y),flow_bias);
                coverage += (1.0 - coverage) * transport;
            }
            float seam_fade=1.0;
            if (water_offshore.x!=0.0) {
                const float inward=water_offshore.w-dot(surface.xz,offshore_outward());
                seam_fade=smoothstep(0.0,water.camera_cell_size.w,inward);
            }
            [branch] if (coverage > 0.0) {
                // Surface coverage replaces clear-interface transport. From
                // below, the foam radiance traverses the same prefix as a
                // reflection, including light scattered before the exit.
                float3 foam=water_medium(water_foam_radiance(camera.xyz+offset),scattering,
                    before,bubbles,path.bubble_before_interface);
                if (!from_air) foam+=shafts_before;
                color=lerp(color,foam,coverage*seam_fade);
            }
        }
        [branch] if (from_air && !path.offshore_interface && path.sheet_side==0 && impact_foam_count(water)>0) {
            const float3 offset=interface_at*ray;
            const float coverage=impact_foam_coverage(water,offset.xz,water_interface_footprint(interface_at,relative_y));
            if (coverage>0)
                color=lerp(color,water_medium(water_foam_radiance(camera.xyz+offset),scattering,
                    before,bubbles,path.bubble_before_interface),coverage);
        }
    }
#if defined(POIMA_WATER_AIR_TRANSPORT)
    if (air.enabled) {
        // All reflection, foam and transmission branches share this near
        // air segment. The far air segment belongs only to transmission.
        const float prefix_end=path.length_m>0.0 ? path.wet_span.x : max(0.0,interface_at);
        const float2 prefix=float2(0.0,min(prefix_end,interface_at>=0.0 ? interface_at : prefix_end));
        color=transport_dry_leg(color,camera.xyz,ray,prefix,0.0,air.uv,prefix,true);
    }
#endif
    return clamp(color, -65504.0, 65504.0);
}
