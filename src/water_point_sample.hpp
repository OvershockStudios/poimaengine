// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/water_region.hpp"

namespace poima::water {

enum class PointColumn { none, grid, offshore, reservoir };

struct PointSample {
    PointColumn kind=PointColumn::none;
    Cell cell{};
    std::string_view reservoir{};
    double floor=0, surface=0, depth=0, submersion=0;
    std::optional<std::array<double,3>> normal;
    std::optional<std::array<double,3>> current;
};

// Match runtime.water.inspect precedence even where authored footprints overlap.
// An optional current is available only at submerged finite-grid samples.
inline PointSample sample_committed_point(const Region* region,double x,double y,double z) {
    PointSample sample;
    if(!region)return sample;
    if(const auto column=region->sample_world(x,z,&sample.normal)) {
        sample.kind=PointColumn::grid;
        sample.cell=column->cell;
        sample.floor=column->floor_height_m;
        sample.surface=column->surface_height_m;
        sample.depth=column->depth_m;
        sample.submersion=column->submersion_at(y);
        if(region->currents() && sample.submersion>0)
            sample.current=region->current_at(column->cell,x,z);
    } else if(const auto sea=region->offshore_levels(x,z)) {
        sample.kind=PointColumn::offshore;
        sample.floor=(*sea)[0];
        sample.surface=(*sea)[1];
        sample.depth=sample.surface-sample.floor;
        sample.normal=std::array<double,3>{0,1,0};
        if(y>=sample.floor && y<sample.surface)sample.submersion=sample.surface-y;
    } else if(region->storage()) {
        if(const auto tank=region->storage()->sample_world_committed(x,z)) {
            sample.kind=PointColumn::reservoir;
            sample.reservoir=tank->id;
            sample.floor=tank->floor_height_m;
            sample.surface=tank->surface_height_m;
            sample.depth=sample.surface-sample.floor;
            sample.normal=std::array<double,3>{0,1,0};
            sample.submersion=tank->submersion_at(y);
        }
    }
    return sample;
}

}
