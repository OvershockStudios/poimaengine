// SPDX-License-Identifier: Apache-2.0
// Clip a ray interval against an affine half-plane. Shared wedge edges are
// owned by the lowest index, including rays that lie on an edge throughout.
bool clip_above_water_plane(float origin,float slope,bool owns_edge,inout float entry,inout float exit) {
    if (abs(slope)<1e-8) return owns_edge ? origin>=0.0 : origin>0.0;
    const float root=-origin/slope;
    if (slope>0.0) entry=max(entry,root);
    else exit=min(exit,root);
    return exit>entry;
}

void integrate_fitted_water(WaterColumn column,float3 eye,float3 ray,float2 start,float2 motion,float size,
                            float entry,float exit,float max_distance,bool find_interface,inout WaterPath path) {
    float2 wet_intervals[8];
    float interface_m=-1.0;
    const bool seek=find_interface && path.interface_m<0.0;
    float2 gradient=0;
    bool enters=false;
    float length_m=0.0;
    const bool connected=water_connected_surface(column);
    const uint count=connected ? 8u : 4u;
    [loop] for (uint wedge_index=0u;wedge_index<count;++wedge_index) {
        wet_intervals[wedge_index]=0.0;
        const uint side=connected ? wedge_index/2u : wedge_index;
        const uint half_side=wedge_index&1u;
        if (!water_wedge_active(column,side)) continue;
        const uint next=(side+1u)%4u;
        const float stage=column.stages[side];
        const float3 bed=water_bed_plane(column,side);
        const float3 depth=float3(stage+column.swell_center_m-column.floor_m,
            stage+column.swell_corners[side]-column.corners[side],
            stage+column.swell_corners[next]-column.corners[next]);
        if (!connected && max(depth.x,max(depth.y,depth.z))<=0.0) continue;
        const float2 p=water_bed_wedge_point(start,side),d=water_bed_orient(motion,side);
        const float floor=bed.x+dot(bed.yz,p);
        const float floor_direction=dot(bed.yz,d);
        const float3 swell=water_swell_plane(column,side);
        const float3 top_plane=connected ? water_top_plane(column,side,half_side) : swell;
        const float surface=connected ? top_plane.x+dot(top_plane.yz,p) : stage+(swell.x+dot(swell.yz,p));
        const float surface_direction=dot(top_plane.yz,d);
        const float relative_direction=ray.y-surface_direction;
        if (seek && abs(relative_direction)>=1e-8) {
            const float top=(surface-eye.y)/relative_direction;
            // Classify the interface point once. Clipping the ray against
            // each wedge also divides by the diagonal slope, and that root
            // can round to the opposite side of the same interface point.
            const float2 hit=saturate(start+motion*top);
            if (top>=entry && top<=exit && top<max_distance &&
                surface+surface_direction*top>floor+floor_direction*top &&
                (interface_m<0.0 || top<interface_m) &&
                water_bed_side(hit)==side &&
                (!connected || (water_bed_wedge_point(hit,side).x>.5 ? 1u : 0u)==half_side)) {
                interface_m=top;
                gradient=water_plane_gradient(top_plane.yz,side)/size;
                enters=relative_direction<0.0;
            }
        }
        float lower=entry,upper=exit;
        if (!clip_above_water_plane(p.x-p.y,d.x-d.y,side==0u,lower,upper) ||
            !clip_above_water_plane(1.0-p.x-p.y,-d.x-d.y,side<3u,lower,upper) ||
            !clip_above_water_plane(eye.y-floor,ray.y-floor_direction,true,lower,upper)) continue;
        if (connected) {
            const float direction=half_side==0u ? -1.0 : 1.0;
            if (!clip_above_water_plane(direction*(p.x-.5),direction*d.x,half_side==0u,lower,upper)) continue;
        }
        if (!clip_above_water_plane(surface-eye.y,-relative_direction,false,lower,upper)) continue;
        wet_intervals[wedge_index]=float2(lower,upper);
        include_water_sun_span(path,lower,upper);
        length_m+=upper-lower;
    }
    if (interface_m>=0.0) {
        path.interface_m=interface_m;
        path.interface_gradient=gradient;
        path.enters=enters;
        path.water_before_interface_m=path.length_m;
        [loop] for (uint j=0u;j<count;++j)
            path.water_before_interface_m+=max(0.0,min(interface_m,wet_intervals[j].y)-wet_intervals[j].x);
    }
    path.length_m+=length_m;
}
