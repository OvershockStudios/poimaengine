// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace poima::water {

inline constexpr std::uint32_t max_foam_bed_samples_per_axis=129;
inline constexpr double max_foam_bed_extent_m=512.0;
inline constexpr std::uint32_t foam_bed_header_words=8;
inline constexpr std::uint64_t max_foam_bed_buffer_bytes=
    sizeof(float)*(foam_bed_header_words+max_foam_bed_samples_per_axis*max_foam_bed_samples_per_axis);

struct FoamBed {
    double origin_x_m=0, origin_z_m=0;
    double spacing_m=0, fade_m=0;
    std::uint32_t samples_x=0, samples_z=0;
    std::vector<std::int32_t> heights_mm;
};

inline bool valid_foam_bed_layout(const FoamBed& bed) noexcept {
    const double width=(bed.samples_x-1.0)*bed.spacing_m;
    const double depth=(bed.samples_z-1.0)*bed.spacing_m;
    return bed.samples_x>=3 && bed.samples_x<=max_foam_bed_samples_per_axis &&
        bed.samples_z>=3 && bed.samples_z<=max_foam_bed_samples_per_axis &&
        std::isfinite(bed.origin_x_m) && std::isfinite(bed.origin_z_m) &&
        bed.spacing_m>=.25 && std::max(width,depth)<=max_foam_bed_extent_m &&
        bed.fade_m>=bed.spacing_m && bed.fade_m<=.5*std::min(width,depth);
}

inline bool valid_foam_bed_samples(const FoamBed& bed) noexcept {
    return bed.heights_mm.size()==std::size_t(bed.samples_x)*bed.samples_z &&
        std::ranges::all_of(bed.heights_mm,[](std::int32_t height) {
            return height>=-1000000000 && height<=1000000000;
        });
}

inline std::vector<float> pack_foam_bed(const FoamBed& bed,const std::array<double,3>& water_origin) {
    std::vector<float> packet{
        static_cast<float>(bed.origin_x_m-water_origin[0]),static_cast<float>(bed.origin_z_m-water_origin[2]),
        static_cast<float>(bed.spacing_m),static_cast<float>(bed.fade_m),
        static_cast<float>(bed.samples_x),static_cast<float>(bed.samples_z),0,0};
    packet.reserve(foam_bed_header_words+bed.heights_mm.size());
    for(auto height:bed.heights_mm) packet.push_back(static_cast<float>(height*.001-water_origin[1]));
    return packet;
}

// Reference for the renderer. It operates on an already accepted water
// interface and never determines whether the underlying column is wet.
inline double sample_foam_bed(const FoamBed& bed, double x_m, double z_m, double coarse_height_m,
    double* weight=nullptr) {
    if (weight) *weight=0;
    const double x=(x_m-bed.origin_x_m)/bed.spacing_m;
    const double z=(z_m-bed.origin_z_m)/bed.spacing_m;
    const double edge=std::min({x,z,bed.samples_x-1-x,bed.samples_z-1-z});
    if (edge<=0) return coarse_height_m;
    const auto ix=static_cast<std::uint32_t>(x),iz=static_cast<std::uint32_t>(z);
    const auto first=iz*bed.samples_x+ix;
    const auto height=[&](std::uint32_t index){ return bed.heights_mm[index]*.001; };
    const double near_height=std::lerp(height(first),height(first+1),x-ix);
    const double far_height=std::lerp(height(first+bed.samples_x),height(first+bed.samples_x+1),x-ix);
    const double t=std::min(1.0,edge*bed.spacing_m/bed.fade_m);
    const double blend=t*t*(3-2*t);
    if (weight) *weight=blend;
    return std::lerp(coarse_height_m,std::lerp(near_height,far_height,z-iz),blend);
}

}
