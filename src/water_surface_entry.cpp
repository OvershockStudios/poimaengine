// SPDX-License-Identifier: Apache-2.0
#include "poima/water_region.hpp"

#include <cmath>
#include <limits>

namespace poima::water {
namespace {

using Position = std::array<double,3>;

struct GridAxis {
    double start, delta, origin, size;
    int count;

    double edge(int index) const { return origin+index*size; }

    bool clip(double& enter, double& exit) const {
        if (delta==0) return start>=origin && start<edge(count);
        const auto a=(origin-start)/delta, b=(edge(count)-start)/delta;
        enter=std::max(enter,std::min(a,b));
        exit=std::min(exit,std::max(a,b));
        return enter<=exit;
    }

    int cell_at(double fraction) const {
        const auto position=std::fma(fraction,delta,start);
        auto index=static_cast<int>(std::clamp(std::floor((position-origin)/size),0.,double(count-1)));
        // Use the same world-space boundaries as Grid::sample_world.
        if (index+1<count && position>=edge(index+1)) ++index;
        else if (index>0 && position<edge(index)) --index;
        return index;
    }

    double exit_at(int index) const {
        if (delta==0) return std::numeric_limits<double>::infinity();
        return (edge(index+(delta>0 ? 1 : 0))-start)/delta;
    }
};

Position along(const Position& from,const Position& delta,double fraction) {
    return {std::fma(fraction,delta[0],from[0]),std::fma(fraction,delta[1],from[1]),
        std::fma(fraction,delta[2],from[2])};
}

}

FittedWaterBed Region::presentation_bed(Cell cell) const {
    auto bed=fitted_bed(cell);
    if (!optics_ || !optics_->continuous_surface) return bed;
    const auto& config=grid_.config();
    const auto current=grid_.sample(cell);
    const bool wet=current.depth_m>0;
    const auto& sea=optics_->offshore;
    const double max_step=optics_->continuous_surface->max_stage_step_m;
    constexpr std::array<int,4> dx{0,1,0,-1},dz{-1,0,1,0};
    constexpr std::array<int,4> corner_x{0,1,1,0},corner_z{0,0,1,1};
    const int x=static_cast<int>(cell.x),z=static_cast<int>(cell.z);
    const auto sample=[&](int sx,int sz) -> std::optional<CellSample> {
        if (sx<0 || sz<0 || sx>=static_cast<int>(config.cells_x) || sz>=static_cast<int>(config.cells_z))
            return std::nullopt;
        return grid_.sample({static_cast<std::uint32_t>(sx),static_cast<std::uint32_t>(sz)});
    };
    const auto terrain_corner=[&](std::uint32_t vx,std::uint32_t vz) {
        return shore_corner_heights_m_[static_cast<std::size_t>(vz)*(config.cells_x+1)+vx];
    };
    const auto coast_vertex=[&](std::uint32_t vx,std::uint32_t vz) {
        if (!sea) return false;
        switch (sea->edge) {
        case WaterEdge::min_z:return vz==0;
        case WaterEdge::max_x:return vx==config.cells_x;
        case WaterEdge::max_z:return vz==config.cells_z;
        case WaterEdge::min_x:return vx==0;
        }
        return false;
    };
    const auto face=[&](Cell a,Cell b) {
        return grid_.face({std::min(a.x,b.x),std::min(a.z,b.z)},a.x!=b.x ? FaceAxis::x : FaceAxis::z);
    };
    const auto open_wet_face=[&](const CellSample& a,const CellSample& b) {
        if (a.depth_m<=0 || b.depth_m<=0 || std::abs(a.surface_height_m-b.surface_height_m)>max_step) return false;
        const auto control=face(a.cell,b.cell);
        const auto sill=std::max(a.floor_height_m,b.floor_height_m);
        return control.openness>0 &&
            std::min(a.surface_height_m,b.surface_height_m)>std::max(sill,control.sill_height_m.value_or(sill));
    };
    const auto bank_face=[&](const CellSample& dry,const CellSample& donor) {
        if (dry.depth_m!=0 || donor.depth_m<=0 || donor.surface_height_m>dry.floor_height_m) return false;
        const auto edge_x=std::max(dry.cell.x,donor.cell.x);
        const auto edge_z=std::max(dry.cell.z,donor.cell.z);
        const bool x_face=dry.cell.x!=donor.cell.x;
        const auto edge_bed=std::min(terrain_corner(edge_x,edge_z),
            terrain_corner(edge_x+!x_face,edge_z+x_face));
        const auto control=face(dry.cell,donor.cell);
        return control.openness>0 && donor.surface_height_m+swell_amplitude_m_>edge_bed &&
            (!control.sill_height_m || donor.surface_height_m>*control.sill_height_m);
    };
    const auto wave_at=[&](std::uint32_t vx,std::uint32_t vz) {
        return swell_at(vx,vz)+(wakes_ ? wakes_->corner(vx,vz) : 0.);
    };
    const auto corner_top=[&](Cell participant,std::uint32_t vx,std::uint32_t vz) {
        if (coast_vertex(vx,vz)) return sea->surface_height_m;
        const int ix=static_cast<int>(vx),iz=static_cast<int>(vz);
        const std::array cells{sample(ix-1,iz-1),sample(ix,iz-1),sample(ix,iz),sample(ix-1,iz)};
        std::array<std::size_t,4> group{0,1,2,3};
        std::size_t owner=0;
        for (std::size_t i=0;i<cells.size();++i) {
            const auto j=(i+1)%cells.size();
            if (cells[i] && cells[i]->cell.x==participant.x && cells[i]->cell.z==participant.z) owner=i;
            if (cells[i] && cells[j] && open_wet_face(*cells[i],*cells[j])) {
                const auto previous=group[j],next=group[i];
                for (auto& id:group) if (id==previous) id=next;
            }
        }
        const auto component=group[owner];
        for (std::size_t i=0;i<cells.size();++i) {
            if (!cells[i] || cells[i]->depth_m>0) continue;
            const auto prior=(i+3)%cells.size(),next=(i+1)%cells.size();
            // When two disconnected donors face the same dry corner, their
            // bank triangles meet the bed, never forming a wet shortcut.
            if (cells[prior] && cells[next] && group[prior]!=group[next] &&
                (component==group[prior] || component==group[next]) &&
                bank_face(*cells[i],*cells[prior]) && bank_face(*cells[i],*cells[next]))
                return terrain_corner(vx,vz);
        }
        double level=0;
        unsigned count=0;
        for (std::size_t i=0;i<cells.size();++i) if (group[i]==component) {
            level+=cells[i]->surface_height_m;
            ++count;
        }
        return level/count+wave_at(vx,vz);
    };

    const std::array boundary{cell.z==0,cell.x+1==config.cells_x,cell.z+1==config.cells_z,cell.x==0};
    ContinuousWaterFan top{wet ? current.surface_height_m+bed.swell_center_m : bed.center_m,bed.corners_m,{}};
    bed.inactive_wedges=wet ? 0u : 0xfu;
    std::array<std::optional<Cell>,4> corner_donor{};
    if (wet) corner_donor.fill(cell);
    for (std::size_t side=0;side<dx.size();++side) {
        const auto peer=sample(x+dx[side],z+dz[side]);
        const bool ocean=sea && boundary[side] && static_cast<std::size_t>(sea->edge)==side;
        const bool bank=!wet && peer && bank_face(current,*peer);
        if (!wet && !bank && !ocean) continue;
        bed.inactive_wedges&=~(1u<<side);
        const auto next=(side+1)%dx.size();
        const auto vx=cell.x+static_cast<std::uint32_t>(corner_x[side]);
        const auto vz=cell.z+static_cast<std::uint32_t>(corner_z[side]);
        const auto nx=cell.x+static_cast<std::uint32_t>(corner_x[next]);
        const auto nz=cell.z+static_cast<std::uint32_t>(corner_z[next]);
        if (bank) {
            corner_donor[side]=peer->cell;
            corner_donor[next]=peer->cell;
        }
        double stage=bank ? peer->surface_height_m : current.surface_height_m;
        if (wet && peer && open_wet_face(current,*peer)) stage=.5*(stage+peer->surface_height_m);
        top.midpoints_m[side]=ocean ? sea->surface_height_m : stage+.5*(wave_at(vx,vz)+wave_at(nx,nz));
    }
    for (std::size_t corner=0;corner<corner_donor.size();++corner) {
        const auto vx=cell.x+static_cast<std::uint32_t>(corner_x[corner]);
        const auto vz=cell.z+static_cast<std::uint32_t>(corner_z[corner]);
        if (coast_vertex(vx,vz))top.corners_m[corner]=sea->surface_height_m;
        else if (const auto donor=corner_donor[corner])top.corners_m[corner]=corner_top(*donor,vx,vz);
    }
    if (bed.inactive_wedges!=0xfu) bed.continuous=top;
    return bed;
}

std::optional<SurfaceEntry> Region::surface_entry(const Position& from,const Position& to) const {
    const auto bounded=[](double axis) { return std::isfinite(axis) && std::abs(axis)<=1e6; };
    if (!std::ranges::all_of(from,bounded) || !std::ranges::all_of(to,bounded)) return std::nullopt;
    auto hit=terrain_surface_entry(from,to);
    if (!storage_ || to[1]>=from[1]) return hit;
    const Position delta{to[0]-from[0],to[1]-from[1],to[2]-from[2]};
    for (const auto i : storage_->placed()) {
        const auto sample=storage_->sample(i);
        if (sample.surface_height_m<=sample.floor_height_m) continue;
        const auto fraction=(sample.surface_height_m-from[1])/delta[1];
        if (fraction<0 || fraction>1 || (hit && fraction>=hit->fraction)) continue;
        auto point=along(from,delta,fraction);
        if (!sample.footprint.contains(point[0],point[2])) continue;
        point[1]=sample.surface_height_m;
        hit=SurfaceEntry{fraction,point,{0,1,0},std::nullopt,sample.id};
    }
    return hit;
}

std::optional<SurfaceEntry> Region::terrain_surface_entry(const Position& from,const Position& to) const {
    const Position delta{to[0]-from[0],to[1]-from[1],to[2]-from[2]};
    const auto& config=grid_.config();
    const auto size=config.cell_size_m;
    const GridAxis x{from[0],delta[0],config.origin_x_m,size,static_cast<int>(config.cells_x)};
    const GridAxis z{from[2],delta[2],config.origin_z_m,size,static_cast<int>(config.cells_z)};
    std::optional<SurfaceEntry> offshore;
    if (optics_ && optics_->offshore && delta[1]<0) {
        const auto stage=optics_->offshore->surface_height_m;
        const auto t=(stage-from[1])/delta[1];
        if (t>=0 && t<=1) {
            auto point=along(from,delta,t);
            if (!grid_.sample_world(point[0],point[2]) && offshore_levels(point[0],point[2])) {
                point[1]=stage;
                offshore=SurfaceEntry{t,point,{0,1,0},std::nullopt};
            }
        }
    }
    double enter=0, exit=offshore ? offshore->fraction : 1.;
    if (!x.clip(enter,exit) || !z.clip(enter,exit)) return offshore;
    int ix=x.cell_at(enter),iz=z.cell_at(enter);
    // Visit crossed cells in order. Each move passes at least one grid line.
    while (ix>=0 && ix<x.count && iz>=0 && iz<z.count && enter<=exit) {
        const auto x_exit=x.exit_at(ix),z_exit=z.exit_at(iz);
        const auto end=std::min({x_exit,z_exit,exit});
        const Cell cell{static_cast<std::uint32_t>(ix),static_cast<std::uint32_t>(iz)};
        if (shore_corner_heights_m_.empty()) {
            const auto sample=grid_.sample(cell);
            if (sample.depth_m>0 && delta[1]<0) {
                const auto t=(sample.surface_height_m-from[1])/delta[1];
                if (t>=enter && t<=end) {
                    auto point=along(from,delta,t);
                    point[1]=sample.surface_height_m;
                    return SurfaceEntry{t,point,{0,1,0},cell};
                }
            }
        } else {
            const auto bed=presentation_bed(cell);
            const auto* midpoints=bed.continuous ? &bed.continuous->midpoints_m : nullptr;
            const auto center=bed.continuous ? bed.continuous->center_m : bed.swell_center_m;
            const auto& corners=bed.continuous ? bed.continuous->corners_m : bed.swell_corners_m;
            const auto start=along(from,delta,enter);
            const auto cell_x=x.edge(ix),cell_z=z.edge(iz);
            const auto u=(start[0]-cell_x)/size,v=(start[2]-cell_z)/size;
            std::optional<SurfaceEntry> closest;
            for (std::size_t side=0;side<4;++side) {
                if (bed.inactive_wedges & (1u<<side)) continue;
                for (unsigned half=0;half<(midpoints ? 2u : 1u);++half) {
                    const bool second=half!=0;
                    const auto gradient=fitted_water_gradient(center,corners,side,size,midpoints,second);
                    const auto slope=delta[1]-gradient[0]*delta[0]-gradient[1]*delta[2];
                    if (slope>=0) continue;
                    const auto stage=midpoints ? 0. : bed.stages_m[side];
                    const auto top_at=[&](double px,double pz) {
                        return stage+fitted_water_surface_fan(center,corners,side,px,pz,midpoints,second);
                    };
                    const auto t=enter+(top_at(u,v)-start[1])/slope;
                    if (!(t>=enter && t<=end) || (closest && t>=closest->fraction)) continue;
                    auto point=along(from,delta,t);
                    const auto s=std::clamp((point[0]-cell_x)/size,0.,1.);
                    const auto r=std::clamp((point[2]-cell_z)/size,0.,1.);
                    if (fitted_water_side(s,r)!=side || (midpoints && fitted_water_second_half(s,r,side)!=second))
                        continue;
                    const auto top=top_at(s,r);
                    if (top<=fitted_water_fan(bed.center_m,bed.corners_m,side,s,r)) continue;
                    const auto scale=1/std::hypot(gradient[0],1.,gradient[1]);
                    point[1]=top;
                    closest=SurfaceEntry{t,point,{-gradient[0]*scale,scale,-gradient[1]*scale},cell};
                }
            }
            if (closest) return closest;
        }
        if (x_exit>end && z_exit>end) break;
        if (x_exit==end) ix+=delta[0]>0 ? 1 : -1;
        if (z_exit==end) iz+=delta[2]>0 ? 1 : -1;
        enter=std::max(enter,end);
    }
    return offshore;
}

} // namespace poima::water
