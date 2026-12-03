// SPDX-License-Identifier: Apache-2.0
#include "poima/water_bed.hpp"
#include "render_height_fog.hpp"

#include "poima/aerial_perspective_cs.hpp"
#include "poima/atmosphere_dimensions.hpp"
#include "poima/height_fog_aerial_cs.hpp"
#include "poima/height_fog_cs.hpp"
#include "poima/height_fog_clouds_cs.hpp"
#include "poima/height_fog_water_cs.hpp"
#include "poima/height_fog_water_aerial_cs.hpp"
#include "poima/height_fog_water_bed_cs.hpp"
#include "poima/height_fog_water_bed_aerial_cs.hpp"
#include "poima/render_schedule.hpp"
#include "poima/scene.hpp"
#include "render_embedded_shader.hpp"
#include "water_render_packet.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <numbers>
#include <stdexcept>
#include <utility>

namespace poima::height_fog {
namespace {
struct alignas(16) FogConstants {
    std::array<float, 4> ambient_density;
    std::array<float, 4> distance_height;
    std::array<std::uint32_t, 4> spot_ordinals;
    std::array<float, 4> scattering;
};
struct alignas(16) FogAerialConstants {
    FogConstants fog;
    std::array<float, 4> aerial;
};
struct alignas(16) FogWaterConstants {
    FogConstants fog;
    WaterParameters water;
};
struct alignas(16) FogAerialWaterConstants {
    FogAerialConstants fog;
    WaterParameters water;
};
static_assert(sizeof(FogConstants) == 64 && offsetof(FogConstants, distance_height) == 16 &&
              offsetof(FogConstants, spot_ordinals) == 32 && offsetof(FogConstants, scattering) == 48);
static_assert(sizeof(FogAerialConstants) == 80 && offsetof(FogAerialConstants, aerial) == 64);
static_assert(sizeof(WaterParameters)==48 && offsetof(WaterParameters,dimensions)==28 &&
              offsetof(WaterParameters,radiance_wave_mode)==32);
static_assert(sizeof(FogWaterConstants)==112 && sizeof(FogAerialWaterConstants)==128);
static_assert(sizeof(AerialParameters) == 48 && offsetof(AerialParameters, sunlight_rgb) == 16 &&
              offsetof(AerialParameters, optics) == 32);

constexpr std::size_t variant(bool aerial, bool water, bool clouds, bool bed) {
    if (bed) return aerial ? 6u : 5u;
    return clouds ? 4u : (aerial ? 1u : 0u) + (water ? 2u : 0u);
}
constexpr std::uint32_t push_size(bool aerial, bool water, bool clouds) {
    return ((aerial || clouds) ? sizeof(FogAerialConstants) : sizeof(FogConstants)) + (water ? sizeof(WaterParameters) : 0);
}

nvrhi::BindingSetDesc fog_binding_desc(const Inputs& inputs, nvrhi::ITexture* destination,
                                      nvrhi::ITexture* scattering, nvrhi::ITexture* transmittance,
                                      nvrhi::ISampler* sampler) {
    nvrhi::BindingSetDesc desc;
    desc
        .addItem(nvrhi::BindingSetItem::ConstantBuffer(1, inputs.frame))
        .addItem(nvrhi::BindingSetItem::PushConstants(0,push_size(inputs.atmosphere_density,inputs.water_columns,inputs.cloud_prefix)))
        .addItem(nvrhi::BindingSetItem::Texture_SRV(0, inputs.surface_hdr))
        .addItem(nvrhi::BindingSetItem::Texture_SRV(1, inputs.depth))
        .addItem(nvrhi::BindingSetItem::Texture_SRV(5, inputs.shadow))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(6, inputs.lights))
        .addItem(nvrhi::BindingSetItem::Texture_UAV(0, destination));
    if (inputs.atmosphere_density) {
        desc.addItem(nvrhi::BindingSetItem::Texture_SRV(2, scattering))
            .addItem(nvrhi::BindingSetItem::Texture_SRV(3, transmittance))
            .addItem(nvrhi::BindingSetItem::Sampler(0, sampler));
    }
    if (inputs.cloud_prefix) {
        desc.addItem(nvrhi::BindingSetItem::Texture_SRV(4, inputs.cloud_prefix))
            .addItem(nvrhi::BindingSetItem::Sampler(0, inputs.cloud_sampler));
    }
    if (inputs.water_columns) {
        desc.addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(7,inputs.water_columns))
            .addItem(nvrhi::BindingSetItem::Texture_SRV(8,inputs.water_specular))
            .addItem(nvrhi::BindingSetItem::Texture_SRV(9,inputs.water_brdf))
            .addItem(nvrhi::BindingSetItem::Texture_SRV(12,inputs.water_atmosphere_view ? inputs.water_atmosphere_view : inputs.water_brdf))
            .addItem(nvrhi::BindingSetItem::Sampler(1,inputs.water_sampler))
            .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(10,inputs.water_reservoirs))
            .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(11,inputs.water_sheets));
    }
    if (inputs.water_foam_bed) desc.addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(15,inputs.water_foam_bed));
    return desc;
}

nvrhi::BindingSetDesc aerial_binding_desc(const Inputs& inputs, nvrhi::ITexture* scattering,
                                         nvrhi::ITexture* transmittance, nvrhi::ISampler* sampler) {
    return nvrhi::BindingSetDesc()
        .addItem(nvrhi::BindingSetItem::ConstantBuffer(1, inputs.frame))
        .addItem(nvrhi::BindingSetItem::PushConstants(0, sizeof(AerialParameters)))
        .addItem(nvrhi::BindingSetItem::Texture_SRV(0, inputs.atmosphere_density))
        .addItem(nvrhi::BindingSetItem::Sampler(0, sampler))
        .addItem(nvrhi::BindingSetItem::Texture_UAV(0, scattering))
        .addItem(nvrhi::BindingSetItem::Texture_UAV(1, transmittance));
}

nvrhi::ComputePipelineHandle make_pipeline(nvrhi::IDevice& device, nvrhi::IBindingLayout* layout, const auto& spirv) {
    const auto shader = create_embedded_shader(&device,
        nvrhi::ShaderDesc(nvrhi::ShaderType::Compute).setEntryName("compute_main"), spirv);
    if (!shader || !layout) throw std::runtime_error("Atmospheric media shader or layout creation failed.");
    auto pipeline = device.createComputePipeline(nvrhi::ComputePipelineDesc().setComputeShader(shader).addBindingLayout(layout));
    if (!pipeline) throw std::runtime_error("Atmospheric media pipeline creation failed.");
    return pipeline;
}

void require_bindings(nvrhi::IBindingSet* bindings, const nvrhi::BindingSetDesc& expected) {
    if (!bindings) throw std::runtime_error("Atmospheric media schedule has no prepared bindings.");
    const auto& actual = bindings->getDesc()->bindings;
    if (actual.size() != expected.bindings.size())
        throw std::runtime_error("Atmospheric media schedule binding count changed.");
    for (std::size_t i = 0; i < actual.size(); ++i) {
        if (!(actual[i] == expected.bindings[i]))
            throw std::runtime_error("Atmospheric media binding differs from its validated schedule.");
    }
}
}

WaterView project_water_view(const SceneWaterVolume& water,const std::array<double,3>& eye,float wave_mode,
                            double scattering_scale) {
    namespace rs=render_schedule;
    const auto& sea=water.optics.offshore;
    const bool shaped=water.displaced_surface() || sea.has_value();
    static_assert(sizeof(SceneWaterColumn)==rs::water_column_bytes);
    static_assert(offsetof(SceneWaterColumn,corners)==16 && offsetof(SceneWaterColumn,swell_corners)==48);
    static_assert(max_scene_water_wave_layers==max_offshore_swell_layers);
    static_assert(rs::max_water_column_side<64);
    if (water.optics.continuous_surface && !valid_water_continuous_surface(*water.optics.continuous_surface))
        throw std::runtime_error("Invalid continuous fitted water profile.");
    if (water.optics.foam_surface && (!water.shore_foam_transport ||
        !valid_water_foam_surface(*water.optics.foam_surface)))
        throw std::runtime_error("Invalid transported foam surface.");
    if (water.cells_x==0 || water.cells_z==0 || water.cells_x>rs::max_water_column_side ||
        water.cells_z>rs::max_water_column_side || water.columns.size()!=water.cells_x*water.cells_z ||
        !(water.cell_size_m>=.01 && water.cell_size_m<=256) ||
        ((shaped || water.shore_foam_transport) && !water.optics.follow_terrain))
        throw std::runtime_error("Invalid water optics column grid.");
    if (!std::ranges::all_of(water.columns,[&](const SceneWaterColumn& cell) {
        const auto finite=[](auto lane){return std::isfinite(lane);};
        return std::isfinite(cell.floor_m) && std::isfinite(cell.stage_m) && cell.floor_m<=cell.stage_m &&
            (cell.flags&1u)==static_cast<std::uint32_t>(water.optics.follow_terrain) &&
            (!cell.continuous_surface() || water.optics.continuous_surface) &&
            (water.optics.foam_surface ? cell.foam_flow_bias_bits()!=32u : cell.foam_flow_bias_bits()==0) &&
            (water.shore_foam_transport ||
                (cell.foam_coverage_unorm()==0 && cell.foam_neighbors()==0)) &&
            cell.inactive_wedges()<=(water.displaced_surface() ? 0xfu : 0u) &&
            (!water.optics.follow_terrain ||
             (std::ranges::all_of(cell.corners,finite) && std::ranges::all_of(cell.stages,finite))) &&
            (shaped ?
                finite(cell.swell_center_m) && std::ranges::all_of(cell.swell_corners,finite) :
                cell.swell_center_m==0 && cell.swell_corners==std::array<float,4>{});
    })) throw std::runtime_error("Invalid water column height.");

    if (!(scattering_scale>=0 && scattering_scale<=1))
        throw std::runtime_error("Invalid water scattering scale.");
    WaterView result{};
    result.foam_transport_columns=poima::water::foam_transport_columns(water);
    if (water.optics.continuous_surface)
        result.continuous_columns=static_cast<std::uint32_t>(std::ranges::count_if(water.columns,
            [](const auto& cell) { return cell.continuous_surface() && cell.inactive_wedges()!=0xfu; }));
    auto& parameters=result.parameters;
    std::array<double,3> local{};
    for (std::size_t axis=0;axis<local.size();++axis) {
        local[axis]=eye[axis]-water.origin_m[axis];
        const double extinction=water.optics.extinction_per_m[axis],scatter=water.optics.scattered_radiance[axis];
        if (!(std::isfinite(local[axis]) && std::abs(local[axis])<=std::numeric_limits<float>::max() &&
            extinction>=0 && extinction<=8 && scatter>=0 && scatter<=16))
            throw std::runtime_error("Invalid water optics coefficients or origin.");
        parameters.camera_cell_size[axis]=static_cast<float>(local[axis]);
        parameters.extinction_per_m[axis]=static_cast<float>(extinction);
        parameters.radiance_wave_mode[axis]=static_cast<float>(scatter*scattering_scale);
    }
    parameters.camera_cell_size[3]=static_cast<float>(water.cell_size_m);
    parameters.dimensions=poima::water::water_grid_packet(water.cells_x,water.cells_z,
        result.foam_transport_columns>0,water.optics.refraction,shaped,water.optics.screen_space_underwater_tir);
    parameters.radiance_wave_mode[3]=wave_mode;
    const double x=local[0]/water.cell_size_m,z=local[2]/water.cell_size_m;
    if (sea) {
        const double level=sea->surface_height_m-water.origin_m[1];
        const double bed=level-sea->depth_m;
        const auto edge=static_cast<std::uint32_t>(sea->edge);
        if (edge>3 || !(std::abs(sea->surface_height_m)<=1e6) || !(sea->depth_m>=.1 && sea->depth_m<=10'000))
            throw std::runtime_error("Invalid offshore water edge or levels.");
        const double boundary=sea->edge==WaterEdge::max_x ? water.cells_x*water.cell_size_m :
            sea->edge==WaterEdge::max_z ? water.cells_z*water.cell_size_m : 0;
        result.offshore={static_cast<float>(edge+1),static_cast<float>(level),static_cast<float>(bed),
            static_cast<float>(boundary)};
        if (sea->contains(x,z,water.cells_x,water.cells_z) && local[1]>=bed && local[1]<level)
            result.submersion_m=level-local[1];
        constexpr auto tau=2*std::numbers::pi;
        float combined_slope=0;
        for (const auto& wave : water.offshore_swell) {
            if (wave.slope==0) continue;
            const auto length=std::hypot(wave.direction[0],wave.direction[1]);
            const auto k=wave.radians_per_metre;
            if (!(std::abs(length-1)<.0001f && wave.slope>0 && wave.slope<=.4f &&
                  k>=static_cast<float>(tau/1024) && k<=static_cast<float>(tau/std::max(.1,4*water.cell_size_m)) &&
                  wave.phase_radians>=0 && wave.phase_radians<=static_cast<float>(tau)))
                throw std::runtime_error("Invalid offshore swell presentation layer.");
            combined_slope+=wave.slope;
            const auto amplitude=wave.slope/k;
            if (amplitude>=std::numeric_limits<float>::min())
                result.offshore_swell[result.offshore_swell_layers++]={
                    k*wave.direction[0],k*wave.direction[1],amplitude,wave.phase_radians};
        }
        if (combined_slope>.4000001f || (result.offshore_swell_layers>0 && !water.surface_swell))
            throw std::runtime_error("Offshore shading needs the committed surface swell layers.");
        if (const auto& variation=water.swell_variation) {
            if (!water.surface_swell ||
                !(variation->scale_m>=std::max(.1,8*water.cell_size_m) && variation->scale_m<=65'536 &&
                  variation->strength>0 && variation->strength<=1))
                throw std::runtime_error("Invalid swell variation presentation parameters.");
            result.swell_variation={static_cast<float>(1/variation->scale_m),
                static_cast<float>(WaterSwellVariation::phase_radians*variation->strength/std::numbers::sqrt2),
                static_cast<float>(.5*WaterSwellVariation::amplitude_blend*variation->strength),variation->seed};
        }
    }
    if (x>=0 && z>=0 && x<water.cells_x && z<water.cells_z) {
        const auto ix=static_cast<std::size_t>(x),iz=static_cast<std::size_t>(z);
        const auto& column=water.columns[iz*water.cells_x+ix];
        const std::array<float,4> flat{};
        const bool continuous=column.continuous_surface();
        const auto levels=water.optics.follow_terrain ?
            water::fitted_water_levels(column.floor_m,column.corners,continuous ? flat : column.stages,
                static_cast<float>(x-static_cast<double>(ix)),static_cast<float>(z-static_cast<double>(iz)),
                column.swell_center_m,column.swell_corners,column.inactive_wedges(),continuous ? &column.stages : nullptr) :
            std::array<float,2>{column.floor_m,column.stage_m};
        if (local[1]>=levels[0] && local[1]<levels[1])
            result.submersion_m=static_cast<double>(levels[1])-local[1];
        if (water.optics.continuous_surface) {
            if (levels[1]>levels[0])
                result.camera_fitted_surface_m=water.origin_m[1]+static_cast<double>(levels[1]);
            if (column.stage_m>column.floor_m)
                result.camera_hydraulic_stage_m=water.origin_m[1]+static_cast<double>(column.stage_m);
        }
    }
    static_assert(sizeof(WaterView::Reservoir)==rs::water_reservoir_bytes);
    if (water.reservoirs.size()>rs::max_water_reservoirs) throw std::runtime_error("Too many optical reservoirs.");
    for (const auto& reservoir : water.reservoirs) {
        WaterView::Reservoir box{};
        bool representable=true;
        for (std::size_t axis=0;axis<3;++axis) {
            const auto low=reservoir.min_m[axis],high=reservoir.max_m[axis];
            if (!(low>=-1e6 && high<=1e6 && low<high)) throw std::runtime_error("Invalid optical reservoir bounds.");
            box.low_m[axis]=static_cast<float>(low-eye[axis]);
            box.high_m[axis]=static_cast<float>(high-eye[axis]);
            representable &= box.low_m[axis]<box.high_m[axis];
        }
        if (representable) result.reservoirs.push_back(box);
        if (box.low_m[0]<=0 && box.high_m[0]>0 && box.low_m[1]<=0 && box.high_m[1]>0 &&
                box.low_m[2]<=0 && box.high_m[2]>0)
            result.submersion_m=reservoir.max_m[1]-eye[1];
    }
    parameters.dimensions |= static_cast<std::uint32_t>(result.reservoirs.size())<<18u;
    static_assert(sizeof(WaterView::Sheet)==rs::water_sheet_bytes);
    if (water.sheets.size()>rs::max_water_sheets) throw std::runtime_error("Too many optical water sheets.");
    for (const auto& sheet : water.sheets) {
        if (!(sheet.width_m>=.01 && sheet.width_m<=256 && sheet.length_m>=.05 && sheet.length_m<=256 &&
            sheet.drop_per_m2>0 && sheet.drop_per_m2<=102401 && sheet.vertical_depth_m>0 && sheet.vertical_depth_m<=8 &&
            sheet.launch_speed_m_s>0 && sheet.launch_speed_m_s<=1e6 && sheet.phase_s>=0 && sheet.phase_s<16 &&
            sheet.aeration>=0 && sheet.aeration<=1 &&
            std::abs(std::hypot(sheet.forward_xz[0],sheet.forward_xz[1])-1)<1e-9 &&
            std::ranges::all_of(sheet.lip_m,[](double x){return std::abs(x)<=1e6;})))
            throw std::runtime_error("Invalid optical water sheet.");
        const auto thickness=static_cast<float>(sheet.vertical_depth_m);
        if (!(thickness>0)) continue;
        result.sheets.push_back({{static_cast<float>(sheet.lip_m[0]-eye[0]),static_cast<float>(sheet.lip_m[1]-eye[1]),
            static_cast<float>(sheet.lip_m[2]-eye[2]),static_cast<float>(sheet.length_m)},
            {static_cast<float>(sheet.forward_xz[0]),static_cast<float>(sheet.forward_xz[1]),
             static_cast<float>(.5*sheet.width_m),static_cast<float>(sheet.aeration)},
            {static_cast<float>(sheet.drop_per_m2),thickness,static_cast<float>(sheet.launch_speed_m_s),static_cast<float>(sheet.phase_s)}});
    }
    result.sheet_count=static_cast<std::uint32_t>(result.sheets.size());
    if (water.impact_foam.size()>rs::max_water_sheets) throw std::runtime_error("Too many impact foam patches.");
    result.sheets.resize(std::max(result.sheets.size(),water.impact_foam.size()));
    for (std::size_t i=0;i<water.impact_foam.size();++i) {
        const auto& f=water.impact_foam[i];
        if (!(f.radius_m>=.05 && f.radius_m<=64 && f.phase_s>=0 && f.phase_s<16 &&
                f.core>=0 && f.core<=1 && f.fringe>=0 && f.fringe<=1 &&
                std::abs(std::hypot(f.forward_xz[0],f.forward_xz[1])-1)<1e-9))
            throw std::runtime_error("Invalid impact foam profile.");
        for (std::size_t axis=0;axis<2;++axis)
            if (!(std::isfinite(f.min_xz_m[axis]) && std::isfinite(f.max_xz_m[axis]) &&
                  f.min_xz_m[axis]<=f.center_xz_m[axis] && f.center_xz_m[axis]<f.max_xz_m[axis]))
                throw std::runtime_error("Impact foam falls outside its receiver.");
        auto& row=result.sheets[result.foam_count++];
        row.foam_center_radius_phase={static_cast<float>(f.center_xz_m[0]-eye[0]),static_cast<float>(f.center_xz_m[1]-eye[2]),
            static_cast<float>(f.radius_m),static_cast<float>(f.phase_s)};
        row.foam_heading_levels={static_cast<float>(f.forward_xz[0]),static_cast<float>(f.forward_xz[1]),
            static_cast<float>(f.core),static_cast<float>(f.fringe)};
        row.foam_bounds={static_cast<float>(f.min_xz_m[0]-eye[0]),static_cast<float>(f.min_xz_m[1]-eye[2]),
            static_cast<float>(f.max_xz_m[0]-eye[0]),static_cast<float>(f.max_xz_m[1]-eye[2])};
    }
    parameters.dimensions |= result.sheet_count<<24u;
    parameters.dimensions |= result.foam_count<<28u;
    return result;
}

nvrhi::BufferHandle allocate_water_columns(nvrhi::IDevice& device) {
    namespace rs=render_schedule;
    constexpr auto side=rs::max_water_column_side;
    auto buffer=device.createBuffer(nvrhi::BufferDesc().setByteSize(side*side*rs::water_column_bytes)
        .setStructStride(rs::water_column_bytes).setInitialState(nvrhi::ResourceStates::ShaderResource)
        .setKeepInitialState(true).setDebugName("Committed water columns"));
    if (!buffer) throw std::runtime_error("Water optics column buffer allocation failed.");
    return buffer;
}

nvrhi::BufferHandle allocate_water_reservoirs(nvrhi::IDevice& device) {
    namespace rs=render_schedule;
    auto buffer=device.createBuffer(nvrhi::BufferDesc().setByteSize(rs::max_water_reservoirs*rs::water_reservoir_bytes)
        .setStructStride(rs::water_reservoir_bytes).setInitialState(nvrhi::ResourceStates::ShaderResource)
        .setKeepInitialState(true).setDebugName("Committed water reservoirs"));
    if (!buffer) throw std::runtime_error("Optical reservoir buffer allocation failed.");
    return buffer;
}

nvrhi::BufferHandle allocate_water_sheets(nvrhi::IDevice& device) {
    namespace rs=render_schedule;
    auto buffer=device.createBuffer(nvrhi::BufferDesc().setByteSize(rs::max_water_sheets*rs::water_sheet_bytes)
        .setStructStride(rs::water_sheet_bytes).setInitialState(nvrhi::ResourceStates::ShaderResource)
        .setKeepInitialState(true).setDebugName("Committed falling water sheets"));
    if (!buffer) throw std::runtime_error("Optical water sheet buffer allocation failed.");
    return buffer;
}

const Pass::Pipeline& Pass::prepare_compositor(nvrhi::IDevice& device, bool aerial, bool water, bool clouds, bool bed) {
    auto& selected=compositors_[variant(aerial,water,clouds,bed)];
    if (selected.handle) return selected;
    nvrhi::BindingLayoutDesc desc;
    desc.setVisibility(nvrhi::ShaderType::Compute)
        .addItem(nvrhi::BindingLayoutItem::ConstantBuffer(1))
        .addItem(nvrhi::BindingLayoutItem::PushConstants(0,push_size(aerial,water,clouds)))
        .addItem(nvrhi::BindingLayoutItem::Texture_SRV(0))
        .addItem(nvrhi::BindingLayoutItem::Texture_SRV(1))
        .addItem(nvrhi::BindingLayoutItem::Texture_SRV(5))
        .addItem(nvrhi::BindingLayoutItem::StructuredBuffer_SRV(6))
        .addItem(nvrhi::BindingLayoutItem::Texture_UAV(0));
    if (aerial) {
        desc.addItem(nvrhi::BindingLayoutItem::Texture_SRV(2))
            .addItem(nvrhi::BindingLayoutItem::Texture_SRV(3))
            .addItem(nvrhi::BindingLayoutItem::Sampler(0));
    }
    if (clouds) {
        desc.addItem(nvrhi::BindingLayoutItem::Texture_SRV(4))
            .addItem(nvrhi::BindingLayoutItem::Sampler(0));
    }
    if (water) {
        desc.addItem(nvrhi::BindingLayoutItem::StructuredBuffer_SRV(7))
            .addItem(nvrhi::BindingLayoutItem::Texture_SRV(8))
            .addItem(nvrhi::BindingLayoutItem::Texture_SRV(9))
            .addItem(nvrhi::BindingLayoutItem::Texture_SRV(12))
            .addItem(nvrhi::BindingLayoutItem::Sampler(1))
            .addItem(nvrhi::BindingLayoutItem::StructuredBuffer_SRV(10))
            .addItem(nvrhi::BindingLayoutItem::StructuredBuffer_SRV(11));
    }
    if (bed) desc.addItem(nvrhi::BindingLayoutItem::StructuredBuffer_SRV(15));
    auto layout = device.createBindingLayout(desc);
    auto pipeline=bed ? (aerial ? make_pipeline(device,layout,poima_height_fog_water_bed_aerial_cs)
                               : make_pipeline(device,layout,poima_height_fog_water_bed_cs)) : clouds ? make_pipeline(device,layout,poima_height_fog_clouds_cs) : water ?
        (aerial ? make_pipeline(device,layout,poima_height_fog_water_aerial_cs)
                : make_pipeline(device,layout,poima_height_fog_water_cs)) :
        (aerial ? make_pipeline(device,layout,poima_height_fog_aerial_cs)
                : make_pipeline(device,layout,poima_height_fog_cs));
    selected = {std::move(layout), std::move(pipeline)};
    return selected;
}

void Pass::prepare_aerial_tables(nvrhi::IDevice& device) {
    if (aerial_compute_.handle) return;
    const auto required = nvrhi::FormatSupport::Texture | nvrhi::FormatSupport::ShaderLoad |
        nvrhi::FormatSupport::ShaderSample | nvrhi::FormatSupport::ShaderUavStore;
    constexpr auto format = nvrhi::Format::RGBA16_FLOAT;
    if ((device.queryFormatSupport(format) & required) != required)
        throw std::runtime_error("Aerial perspective requires filterable, writable RGBA16F tables.");
    nvrhi::TextureDesc desc;
    desc.width = atmosphere::aerial_width;
    desc.height = atmosphere::aerial_height;
    desc.arraySize = atmosphere::aerial_depth;
    desc.dimension = nvrhi::TextureDimension::Texture2DArray;
    desc.format = format;
    desc.isShaderResource = true;
    desc.isUAV = true;
    desc.initialState = nvrhi::ResourceStates::ShaderResource;
    desc.keepInitialState = true;
    desc.debugName = "Aerial perspective in-scattered radiance";
    auto scattering = device.createTexture(desc);
    desc.debugName = "Aerial perspective transmittance";
    auto transmittance = device.createTexture(desc);
    auto sampler = device.createSampler(nvrhi::SamplerDesc().setAllFilters(true)
        .setAllAddressModes(nvrhi::SamplerAddressMode::Clamp));
    if (!scattering || !transmittance || !sampler)
        throw std::runtime_error("Aerial perspective table or sampler allocation failed.");
    auto layout = device.createBindingLayout(nvrhi::BindingLayoutDesc().setVisibility(nvrhi::ShaderType::Compute)
        .addItem(nvrhi::BindingLayoutItem::ConstantBuffer(1))
        .addItem(nvrhi::BindingLayoutItem::PushConstants(0, sizeof(AerialParameters)))
        .addItem(nvrhi::BindingLayoutItem::Texture_SRV(0))
        .addItem(nvrhi::BindingLayoutItem::Sampler(0))
        .addItem(nvrhi::BindingLayoutItem::Texture_UAV(0))
        .addItem(nvrhi::BindingLayoutItem::Texture_UAV(1)));
    auto pipeline = make_pipeline(device, layout, poima_aerial_perspective_cs);
    aerial_scattering_ = std::move(scattering);
    aerial_transmittance_ = std::move(transmittance);
    aerial_sampler_ = std::move(sampler);
    aerial_compute_ = {std::move(layout), std::move(pipeline)};
}

void Pass::prepare(nvrhi::IDevice& device, const Inputs& inputs) {
    if (!inputs.frame || !inputs.surface_hdr || !inputs.depth || !inputs.shadow || !inputs.lights)
        throw std::runtime_error("Height fog requires frame, HDR, depth, shadow and light resources.");
    const auto& surface = inputs.surface_hdr->getDesc();
    const auto& depth = inputs.depth->getDesc();
    const auto& shadow = inputs.shadow->getDesc();
    const auto pixels = std::uint64_t(surface.width) * surface.height;
    if (!pixels || surface.sampleCount != 1 || surface.format != nvrhi::Format::RGBA16_FLOAT ||
        depth.sampleCount != 1 || depth.format != nvrhi::Format::D32 || depth.width != surface.width || depth.height != surface.height ||
        shadow.sampleCount != 1 || shadow.format != nvrhi::Format::D32 || shadow.dimension != nvrhi::TextureDimension::Texture2DArray ||
        pixels > render_schedule::height_fog_budget_bytes / 8)
        throw std::runtime_error("Height fog resources exceed the single-sample 96 MiB profile or have incompatible formats.");

    auto target = fogged_hdr_;
    if (!target) {
        nvrhi::TextureDesc desc;
        desc.width = surface.width;
        desc.height = surface.height;
        desc.format = nvrhi::Format::RGBA16_FLOAT;
        desc.isUAV = true;
        desc.isRenderTarget = true;
        desc.isShaderResource = true;
        desc.initialState = nvrhi::ResourceStates::ShaderResource;
        desc.keepInitialState = true;
        desc.debugName = "Height fog scene radiance";
        target = device.createTexture(desc);
        if (!target) throw std::runtime_error("Height fog image allocation failed.");
    }
    if (target->getDesc().width != surface.width || target->getDesc().height != surface.height ||
        target.Get() == inputs.surface_hdr)
        throw std::runtime_error("Height fog requires a distinct output at the current surface extent.");

    if (bindings_ && inputs_ == inputs) return;
    nvrhi::BindingSetHandle aerial_bindings;
    if (inputs.atmosphere_density) {
        const auto& density = inputs.atmosphere_density->getDesc();
        if (density.format != nvrhi::Format::RGBA32_FLOAT || density.dimension != nvrhi::TextureDimension::Texture2D ||
            density.width != atmosphere::density_width || density.height != atmosphere::density_height ||
            density.sampleCount != 1 || !density.isShaderResource)
            throw std::runtime_error("Aerial perspective requires the atmospheric optical-density table.");
        prepare_aerial_tables(device);
        aerial_bindings = device.createBindingSet(
            aerial_binding_desc(inputs, aerial_scattering_, aerial_transmittance_, aerial_sampler_), aerial_compute_.layout);
        if (!aerial_bindings) throw std::runtime_error("Aerial perspective bindings creation failed.");
    }
    if (inputs.water_columns && (!inputs.water_specular || !inputs.water_brdf || !inputs.water_sampler ||
        !inputs.water_reservoirs || !inputs.water_sheets))
        throw std::runtime_error("Water optics require the prepared environment descriptors.");
    if (inputs.cloud_prefix && (!inputs.cloud_sampler || inputs.atmosphere_density || inputs.water_columns))
        throw std::runtime_error("Opaque-depth cloud composition requires a dry air-only media pass.");
    if (inputs.water_foam_bed && !inputs.water_columns)
        throw std::runtime_error("Foam bathymetry requires committed optical columns.");
    const auto& compositor=prepare_compositor(device,inputs.atmosphere_density,inputs.water_columns,
        inputs.cloud_prefix,inputs.water_foam_bed);
    auto bindings = device.createBindingSet(
        fog_binding_desc(inputs, target, aerial_scattering_, aerial_transmittance_, aerial_sampler_), compositor.layout);
    if (!bindings) throw std::runtime_error("Atmospheric media compositor bindings creation failed.");
    fogged_hdr_ = std::move(target);
    bindings_ = std::move(bindings);
    aerial_bindings_ = std::move(aerial_bindings);
    inputs_ = inputs;
    buffer_bytes_ = pixels * 8;
}

void Pass::clear_targets() noexcept {
    bindings_ = nullptr;
    aerial_bindings_ = nullptr;
    fogged_hdr_ = nullptr;
    inputs_ = {};
    buffer_bytes_ = 0;
}

std::uint64_t Pass::aerial_buffer_bytes() const noexcept {
    return aerial_scattering_ ? 2 * atmosphere::aerial_table_bytes : 0;
}

void Pass::verify_bindings(const render_schedule::Schedule& plan) const {
    const auto& frame = plan.frame;
    const auto texture = [&](render_schedule::ResourceId id) {
        return reinterpret_cast<nvrhi::ITexture*>(plan.resource(id).identity);
    };
    const auto buffer = [&](render_schedule::ResourceId id) {
        return reinterpret_cast<nvrhi::IBuffer*>(plan.resource(id).identity);
    };
    // With all light ordinals zero the pass never reads the light buffer. The Vulkan layout
    // still expects a real descriptor when no light input is in the schedule.
    const bool aerial = plan.settings.aerial_perspective;
    const bool water=frame.water_columns!=render_schedule::none;
    if (aerial != (inputs_.atmosphere_density != nullptr))
        throw std::runtime_error("Aerial perspective state differs from its validated schedule.");
    if (water != (inputs_.water_columns!=nullptr))
        throw std::runtime_error("Water optics state differs from its validated schedule.");
    const Inputs scheduled{
        .frame = buffer(frame.frame),
        .surface_hdr = texture(render_schedule::surface_radiance(frame, plan.settings)),
        .depth = texture(frame.depth),
        .shadow = texture(frame.shadow),
        .lights = render_schedule::world_media_reads_lighting(plan.settings) ? buffer(frame.lights) : inputs_.lights,
        .atmosphere_density = aerial ? texture(frame.atmosphere_density) : nullptr,
        .water_columns=water ? buffer(frame.water_columns) : nullptr,
        .water_specular=water ? texture(frame.ibl_specular) : nullptr,
        .water_brdf=water ? texture(frame.ibl_brdf) : nullptr,
        .water_sampler=inputs_.water_sampler,
        .water_reservoirs=frame.water_reservoirs!=render_schedule::none ? buffer(frame.water_reservoirs) : inputs_.water_reservoirs,
        .water_sheets=frame.water_sheets!=render_schedule::none ? buffer(frame.water_sheets) : inputs_.water_sheets,
        .water_atmosphere_view=plan.settings.water_atmosphere_reflection ? texture(frame.atmosphere_view) : nullptr,
        .cloud_prefix=plan.settings.cloud_depth ? texture(frame.cloud_prefix) : nullptr,
        .cloud_sampler=inputs_.cloud_sampler,
        .water_foam_bed=frame.water_foam_bed!=render_schedule::none ? buffer(frame.water_foam_bed) : nullptr
    };
    const auto scattering = aerial ? texture(frame.aerial_scattering) : nullptr;
    const auto transmittance = aerial ? texture(frame.aerial_transmittance) : nullptr;
    if (aerial) {
        require_bindings(aerial_bindings_, aerial_binding_desc(scheduled, scattering, transmittance, aerial_sampler_));
    }
    require_bindings(bindings_,
        fog_binding_desc(scheduled, texture(frame.fogged_hdr), scattering, transmittance, aerial_sampler_));
}

void Pass::dispatch_aerial(nvrhi::ICommandList& commands, const AerialParameters& parameters) const {
    if (!aerial_bindings_ || !(parameters.optics[1] > 0) || !std::isfinite(parameters.optics[1]))
        throw std::runtime_error("Aerial perspective requires prepared bindings and a positive maximum distance.");
    nvrhi::ComputeState state;
    state.pipeline = aerial_compute_.handle;
    state.bindings.push_back(aerial_bindings_);
    commands.setComputeState(state);
    commands.setPushConstants(&parameters, sizeof(parameters));
    constexpr auto group = atmosphere::thread_group_size;
    commands.dispatch((atmosphere::aerial_width + group - 1) / group,
                      (atmosphere::aerial_height + group - 1) / group, 1);
}

void Pass::dispatch(nvrhi::ICommandList& commands, const HeightFog& profile,
                    const std::array<std::uint32_t, 2>& spot_ordinals, float aerial_max_distance_m,
                    const WaterParameters* water, const std::array<float, 4>* cloud_layer) const {
    if (profile.spot_lights.size() > spot_ordinals.size()) throw std::runtime_error("Height fog supports at most two spotlights.");
    const bool aerial = inputs_.atmosphere_density != nullptr;
    if ((cloud_layer!=nullptr)!=(inputs_.cloud_prefix!=nullptr))
        throw std::runtime_error("Cloud prefix parameters differ from the prepared compositor.");
    if ((water!=nullptr)!=(inputs_.water_columns!=nullptr))
        throw std::runtime_error("Water optics parameters differ from the prepared compositor.");
    if (aerial ? !(aerial_max_distance_m > 0) || !std::isfinite(aerial_max_distance_m) : aerial_max_distance_m != 0)
        throw std::runtime_error("Aerial perspective distance differs from the prepared compositor.");
    FogConstants constants{
        {profile.ambient_radiance[0], profile.ambient_radiance[1], profile.ambient_radiance[2], profile.density_per_m},
        {profile.start_distance_m, profile.max_distance_m, profile.base_height_m, profile.height_falloff_per_m},
        {spot_ordinals[0], spot_ordinals[1], 0, 0},
        {0, 0, profile.anisotropy, 0}
    };
    for (std::size_t i = 0; i < spot_ordinals.size(); ++i) {
        if (!spot_ordinals[i]) continue;
        if (i >= profile.spot_lights.size() || spot_ordinals[i] > max_scene_lights)
            throw std::runtime_error("Height fog spotlight ordinal exceeds the prepared profile.");
        constants.scattering[i] = profile.spot_lights[i].scattering;
    }
    nvrhi::ComputeState state;
    const auto& compositor=compositors_[variant(aerial,inputs_.water_columns!=nullptr,
        inputs_.cloud_prefix!=nullptr,inputs_.water_foam_bed!=nullptr)];
    if (!bindings_ || !compositor.handle)
        throw std::runtime_error("Atmospheric media dispatch requires a prepared compositor and bindings.");
    state.pipeline = compositor.handle;
    state.bindings.push_back(bindings_);
    commands.setComputeState(state);
    if (cloud_layer) {
        const FogAerialConstants extended{constants,*cloud_layer};
        commands.setPushConstants(&extended,sizeof(extended));
    } else if (aerial && water) {
        const FogAerialWaterConstants extended{{constants,{aerial_max_distance_m,0,0,0}},*water};
        commands.setPushConstants(&extended,sizeof(extended));
    } else if (water) {
        const FogWaterConstants extended{constants,*water};
        commands.setPushConstants(&extended,sizeof(extended));
    } else if (aerial) {
        const FogAerialConstants extended{constants, {aerial_max_distance_m, 0, 0, 0}};
        commands.setPushConstants(&extended, sizeof(extended));
    } else {
        commands.setPushConstants(&constants, sizeof(constants));
    }
    const auto& target = fogged_hdr_->getDesc();
    commands.dispatch((target.width + 7) / 8, (target.height + 7) / 8, 1);
}
}
