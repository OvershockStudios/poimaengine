// SPDX-License-Identifier: Apache-2.0
#include "scene_shadow_filter.hlsli"

float shore_bed_height(int2 cell, int2 dimensions) {
    const int2 at = clamp(cell, 0, dimensions - 1);
    return water_columns[at.y * dimensions.x + at.x].floor_m;
}

#ifdef POIMA_WATER_FOAM_BED
// Grid-relative metres, matching WaterConstants and the confirmed interface.
StructuredBuffer<float> water_foam_bed : register(t15);

float foam_bed_height(float2 position, float coarse_height, out float weight) {
    weight=0.0;
    const float spacing=water_foam_bed[2];
    const float2 local=(position-float2(water_foam_bed[0],water_foam_bed[1]))/spacing;
    const uint2 size=uint2(water_foam_bed[4],water_foam_bed[5]);
    const float2 to_edge=min(local,float2(size-1)-local);
    const float edge=min(to_edge.x,to_edge.y);
    [branch] if (edge<=0) return coarse_height;
    const uint2 cell=min(uint2(local),size-2);
    const float2 blend=local-float2(cell);
    const uint first=8u+cell.y*size.x+cell.x;
    const float near_bed=lerp(water_foam_bed[first],water_foam_bed[first+1u],blend.x);
    const float far_bed=lerp(water_foam_bed[first+size.x],water_foam_bed[first+size.x+1u],blend.x);
    weight=smoothstep(0.0,water_foam_bed[3],edge*spacing);
    return lerp(coarse_height,lerp(near_bed,far_bed,blend.y),weight);
}
#endif

// Interpolate across cell centers so a ramp contributes a continuous shallow
// band. The caller has already intersected an actual wet surface.
#ifdef POIMA_WATER_FOAM_BED
#define POIMA_SHORE_BED_RESULT(bed) (bed)
float shore_coarse_bed(WaterConstants water, float3 surface) {
#else
#define POIMA_SHORE_BED_RESULT(bed) max(0.0,surface.y-(bed))
float shore_depth(WaterConstants water, float3 surface) {
#endif
    const float2 local = surface.xz / water.camera_cell_size.w;
    const int2 dimensions = water_grid_dimensions(water);
    const int2 cell = clamp(int2(floor(local)),0,dimensions-1);
    const WaterColumn column = water_columns[cell.y * dimensions.x + cell.x];
    if (has_water_bed_fan(column))
        return POIMA_SHORE_BED_RESULT(water_column_levels(column,saturate(local-float2(cell))).x);

    const float2 lattice = local - 0.5;
    const int2 base = int2(floor(lattice));
    const float2 blend = frac(lattice);
    const float near_bed = lerp(shore_bed_height(base, dimensions),
        shore_bed_height(base + int2(1, 0), dimensions), blend.x);
    const float far_bed = lerp(shore_bed_height(base + int2(0, 1), dimensions),
        shore_bed_height(base + int2(1, 1), dimensions), blend.x);
    return POIMA_SHORE_BED_RESULT(lerp(near_bed,far_bed,blend.y));
}
#undef POIMA_SHORE_BED_RESULT

uint transported_foam_flags(int2 cell, int2 dimensions) {
    const int2 at = clamp(cell, 0, dimensions - 1);
    return water_columns[at.y * dimensions.x + at.x].flags;
}

bool transported_foam_connected(uint flags,uint side) {
    return (flags & (32u << side)) != 0u;
}

float transported_foam_column(uint flags) {
    return float(flags >> 16u) / 65535.0;
}

float transported_foam_flow_bias(uint flags) {
    // Bit 15 belongs to the independent continuous-height selector.
    const int bits=int((flags>>9u)&63u);
    return float(bits>=32 ? bits-64 : bits)/31.0;
}

float transported_foam_coverage(WaterConstants water, float3 surface, out float flow_bias) {
    // Anchor the stencil in the cell that owns the visible interface.
    // A disconnected tap extends the owner's coverage to the barrier.
    const int2 dimensions = water_grid_dimensions(water);
    const float2 local = surface.xz / water.camera_cell_size.w;
    const int2 owner = clamp(int2(floor(local)), 0, dimensions - 1);
    const float2 relative = local - float2(owner) - 0.5;
    const float2 weight = min(abs(relative), 0.5);
    const int2 east_west = int2(relative.x >= 0 ? 1 : -1, 0);
    const int2 north_south = int2(0, relative.y >= 0 ? 1 : -1);
    const uint x_side = relative.x >= 0 ? 1u : 3u;
    const uint z_side = relative.y >= 0 ? 2u : 0u;
    const uint anchor = transported_foam_flags(owner, dimensions);
    const bool x_open = transported_foam_connected(anchor, x_side);
    const bool z_open = transported_foam_connected(anchor, z_side);
    const uint x_flags = x_open ? transported_foam_flags(owner + east_west, dimensions) : anchor;
    const uint z_flags = z_open ? transported_foam_flags(owner + north_south, dimensions) : anchor;
    // Both two-edge routes must connect to the diagonal. A corner alone
    // cannot carry coverage around a closed face.
    const bool corner_open = x_open && z_open && transported_foam_connected(x_flags, z_side) &&
        transported_foam_connected(z_flags, x_side);
    const uint corner = corner_open ? transported_foam_flags(owner + east_west + north_south, dimensions) : anchor;
    flow_bias=0.0;
    [branch] if (water_reflection.w>0.0)
        flow_bias=lerp(lerp(transported_foam_flow_bias(anchor),transported_foam_flow_bias(x_flags),weight.x),
                       lerp(transported_foam_flow_bias(z_flags),transported_foam_flow_bias(corner),weight.x),weight.y);
    return lerp(lerp(transported_foam_column(anchor), transported_foam_column(x_flags), weight.x),
                lerp(transported_foam_column(z_flags), transported_foam_column(corner), weight.x), weight.y);
}

float foam_lattice_value(int2 cell) {
    uint key = asuint(cell.x) * 0x9e3779b9u ^ asuint(cell.y) * 0x85ebca6bu;
    key = (key ^ (key >> 16u)) * 0x7feb352du;
    key = (key ^ (key >> 15u)) * 0x846ca68bu;
    return float((key ^ (key >> 16u)) & 0xffffu) / 65535.0;
}

float foam_noise(float2 at) {
    const int2 base = int2(floor(at));
    const float2 f = frac(at);
    const float2 weight = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(foam_lattice_value(base), foam_lattice_value(base + int2(1, 0)), weight.x),
        lerp(foam_lattice_value(base + int2(0, 1)), foam_lattice_value(base + int2(1, 1)), weight.x), weight.y);
}

// Approximate upper percentiles of the combined stationary noise field.
// The far-field path below uses area density directly.
float foam_raft_threshold(float density) {
    static const float2 knots[12] = {
        float2(0.0,1.0),float2(.01,.83),float2(.04,.77),float2(.10,.714),
        float2(.20,.652),float2(.35,.580),float2(.50,.517),float2(.80,.381),
        float2(.90,.320),float2(.96,.260),float2(.99,.20),float2(1.0,0.0)
    };
    float threshold=0.0;
    [unroll] for (uint i=0u;i<11u;++i) {
        threshold += (knots[i].y-knots[i+1u].y) *
            saturate((knots[i+1u].x-density)/(knots[i+1u].x-knots[i].x));
    }
    return threshold;
}

float patterned_transport_foam(WaterConstants water,float3 surface,float concentration,float footprint,float flow_bias) {
    const float scale=water_reflection.z;
#ifdef POIMA_WATER_FOAM_BED
    const float depth=max(0.0,surface.y-shore_coarse_bed(water,surface));
    const float depth_fade=smoothstep(0.0,min(.30*scale,.18),depth);
#else
    const float depth_fade=smoothstep(0.0,min(.30*scale,.18),shore_depth(water,surface));
#endif
    const float density=concentration*water_reflection.w*depth_fade;
    const float footprint_periods=footprint/scale;
    const float average=smoothstep(.64,1.8,footprint_periods);
    [branch] if (average>=1.0 || density<=0.0) return density;

    // Broad patches with clear gaps. Smaller irregular pores dissolve patch
    // margins, while their contrast tapers before they become subpixel.
    const float2 p=surface.xz/scale;
    const float2 warp=1.2*(float2(foam_noise(p*.39+float2(11.4,3.2)),
        foam_noise(p*.39+float2(-4.7,13.1)))-.5);
    const float2 q=p+warp;
    const float2 axis=float2(dot(q,float2(.8,.6)),dot(q,float2(-.6,.8)));
    const float broad=foam_noise(axis*float2(.44,.69));
    const float medium=foam_noise(axis.yx*float2(-.84,1.24)+float2(8.6,19.4));
    const float pore=1.0-abs(2.0*foam_noise(axis*float2(2.7,4.1)+float2(-3.1,4.7))-1.0);
    // Current biases the broad/secondary fields without moving their phase.
    const float score=(.63-.09*flow_bias)*broad+(.26+.09*flow_bias)*medium+
        .11*lerp(pore,.64,smoothstep(.065,.36,footprint_periods));
    const float peak=.70+.30*density;
    const float threshold=foam_raft_threshold(density/peak);
    const float edge_width=.055+.095*saturate(footprint_periods);
    const float patch=peak*smoothstep(0.0,.015,density)*smoothstep(threshold-edge_width,threshold+edge_width,score);
    return lerp(patch,density,average);
}

float shore_foam_coverage(WaterConstants water, float3 entry, float footprint) {
#ifdef POIMA_WATER_FOAM_BED
    float weight;
    const float bed=foam_bed_height(entry.xz,shore_coarse_bed(water,entry),weight);
    if (weight>0.0 && bed>=entry.y) return 0.0;
    const float depth_fraction = max(0.0,entry.y-bed) / water_shore_foam.x;
#else
    const float depth_fraction = shore_depth(water, entry) / water_shore_foam.x;
#endif
    if (depth_fraction >= 1.0) return 0.0;

    const float phase = water_shore_foam.z;
    const float2 drift = .22 * float2(cos(phase), sin(phase));
    const float coarse = lerp(foam_noise(entry.xz * 1.7 + drift), .5, smoothstep(.16, .60, footprint));
    const float fine = lerp(foam_noise(entry.zx * 6.5 - 2.0 * drift), .5, smoothstep(.036, .15, footprint));
    const float ridge = 1.0 - abs(2.0 * fine - 1.0);
    const float breakup = smoothstep(.26, .78, .7 * coarse + .3 * ridge);
    // Inward-moving bands in depth space, with a persistent low-coverage edge.
    const float crest = .5 + .5 * cos(14.0 * depth_fraction + phase + 1.8 * (coarse - .5));
    const float band = .24 + .76 * smoothstep(.36, .92, crest);
    return water_shore_foam.y * (1.0 - smoothstep(.10, 1.0, depth_fraction)) * breakup * band;
}

float3 water_foam_radiance(float3 surface) {
    float3 irradiance = ambient_exposure.rgb;
    const uint ordinal = uint(water_shore_foam.w);
    [branch] if (ordinal > 0u && ordinal <= light_count.x) {
        SceneLight sun = lights[ordinal - 1u];
        const float3 toward_sun = -sun.direction_range.xyz;
        const float3 up = float3(0, 1, 0);
        sun.cone.z = 0.0;
        const float visibility = light_visibility(sun, surface, up, toward_sun);
        irradiance += sun.color_intensity.rgb * (sun.color_intensity.w * saturate(toward_sun.y) *
            visibility / 3.141592653589793);
    }
    return .82 * irradiance;
}

float impact_foam_coverage(WaterConstants water,float2 offset,float footprint) {
    float uncovered=1.0;
    const uint count=min(impact_foam_count(water),8u);
    [loop] for(uint i=0;i<count;++i) {
        const FallingWaterSheet foam=water_sheets[i];
        if (any(offset<foam.foam_bounds.xy) || any(offset>=foam.foam_bounds.zw)) continue;
        const float4 shape=foam.foam_center_radius_phase;
        const float2 heading=foam.foam_heading_levels.xy;
        const float2 lateral=float2(-heading.y,heading.x);
        const float2 delta=offset-shape.xy;
        const float2 uv=float2(dot(delta,heading),dot(delta,lateral))/shape.z;
        if (abs(uv.x)>1.55 || abs(uv.y)>1.0) continue;
        const float core=1-smoothstep(.12,.42,length(uv*float2(1.2,1)));
        const float outside=length((uv-float2(.23,0))*float2(.8,1.1));
        const float spread=(1-smoothstep(.48,1.0,outside))*(.35+.65*smoothstep(.05,.44,length(uv)));
        const float shift=shape.w*.5;
        const float2 swirl=float2(cos(shift*6.2831853),sin(shift*6.2831853));
        const float coarse=lerp(foam_noise(delta*6.3+swirl*.5),.5,smoothstep(.042,.145,footprint));
        const float detail=lerp(foam_noise(delta*16.0-swirl*.8),.5,smoothstep(.017,.060,footprint));
        const float pattern=smoothstep(.18,.77,.64*coarse+.36*detail);
        const float opacity=pattern*min(.94,core*foam.foam_heading_levels.z+spread*foam.foam_heading_levels.w*.82);
        uncovered*=1-opacity;
    }
    return 1-uncovered;
}
