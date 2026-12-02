// SPDX-License-Identifier: Apache-2.0
#include "particle_scene.hpp"
#include "poima/assets.hpp"
#include "poima/render_schedule.hpp"
#include "poima/runtime.hpp"
#include "poima/water_region.hpp"
#include "water_region_scene.hpp"
#include "water_render_packet.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <numbers>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
using namespace poima;
using namespace poima::water;

void check(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

SceneSnapshot capture(const Region& region) {
    SceneSnapshot scene{};
    append_region_scene(region, scene);
    return scene;
}

void uneven_bed_and_footprint() {
    RegionDefinition definition{};
    definition.config = {.cells_x = 3, .cells_z = 2, .cell_size_m = .75,
                         .origin_x_m = -17.25, .origin_z_m = 8.5};
    definition.floor_heights_m = {10.0, 11.0, 9.625, 9.8, 9.25, 10.125};
    definition.initial_depths_m = {.1, 0, 1.25, 0, .4, 0};
    definition.plan_sha256 = std::string(64, 'a');
    const Region region(definition);
    const auto scene = capture(region);
    check(scene.objects.size() == 1, "A wet region must append one world drawable.");
    const auto& object = scene.objects.front();
    check(object.entity_id == "water-region/" + definition.plan_sha256,
          "Water presentation identity differs from the selected region.");
    check(object.camera_visible && object.stream_geometry && !object.cast_shadows &&
          object.receive_shadows && !object.skin && object.incarnation == 0,
          "Water must be visible world geometry with no shadow casting, pose skin or motion correspondence.");
    check(object.material && object.material->alpha_mode == MaterialAlphaMode::opaque &&
          object.material->metallic == 0 && !object.material->double_sided,
          "Water does not use the expected top-surface PBR material.");
    const auto& mesh = *object.mesh;
    check(mesh.vertices.size() == 12 && mesh.indices.size() == 18 && mesh.influences.empty(),
          "Water generated an unexpected number of vertices or indices for the three wet cells.");
    check(mesh.has_uv && !mesh.textures[0].image && object.textures && object.textures->maps[0].image &&
          !object.textures->maps[0].image->srgb && object.textures->maps[0].image->mips.size() == 1,
          "Streamed water must use one immutable linear depth palette.");
    const auto& palette = object.textures->maps[0].image->mips.front();
    check(palette.width == 2 && palette.height == 1 && palette.rgba.size() == 8 &&
          palette.rgba[2] > palette.rgba[1] && palette.rgba[6] > palette.rgba[5] &&
          palette.rgba[1] > palette.rgba[5],
          "Water depth swatches are not a distinguishable shallow and deep blue.");

    const std::array cells{Cell{0, 0}, Cell{2, 0}, Cell{1, 1}};
    const std::array<Cell, 4> offsets{{{0, 0}, {0, 1}, {1, 1}, {1, 0}}};
    for (std::size_t i = 0; i < cells.size(); ++i) {
        const auto sample = region.grid().sample(cells[i]);
        const auto base = 4 * i;
        for (std::size_t j = 0; j < offsets.size(); ++j) {
            const auto& vertex = mesh.vertices.at(base + j);
            const double x = definition.config.origin_x_m + (cells[i].x + offsets[j].x) * definition.config.cell_size_m;
            const double z = definition.config.origin_z_m + (cells[i].z + offsets[j].z) * definition.config.cell_size_m;
            check(x == object.world[12] + vertex.position[0] && z == object.world[14] + vertex.position[2] &&
                  std::abs(sample.surface_height_m - (object.world[13] + vertex.position[1])) < 1e-6,
                  "Water geometry differs from the sampled cell surface or its world footprint.");
            check(vertex.normal == std::array{0.f, 1.f, 0.f}, "Water mesh normal is not up.");
            check(vertex.uv[0] == static_cast<float>(.25 + .5 * std::min(sample.depth_m, 1.0)) &&
                  vertex.uv[1] == .5f, "Water depth projected to a wrong palette coordinate.");
        }
    }
    for (std::size_t i = 0; i < mesh.indices.size(); i += 3) {
        const auto& a = mesh.vertices.at(mesh.indices.at(i)).position;
        const auto& b = mesh.vertices.at(mesh.indices.at(i + 1)).position;
        const auto& c = mesh.vertices.at(mesh.indices.at(i + 2)).position;
        check((b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]) > 0,
              "Water triangle is inverted or degenerate.");
    }
    const auto repeated = capture(region);
    check(repeated.objects.front().mesh == object.mesh, "Unchanged visible surface rebuilt its immutable geometry.");
}

void gate_and_dry_state() {
    RegionDefinition definition{};
    definition.config = {.cells_x = 2, .cells_z = 1, .origin_x_m = 1.0};
    definition.floor_heights_m = {0, 0};
    definition.initial_depths_m = {1, 0};
    definition.plan_sha256 = std::string(64, 'b');
    definition.faces.push_back({{0, 0}, FaceAxis::x, {.openness = 0, .sill_height_m = {}}, "interact", 1});
    Region region(definition);
    const auto closed = capture(region);
    region.step();
    const auto unchanged = capture(region);
    check(unchanged.objects.front().mesh == closed.objects.front().mesh,
          "A tick without water movement replaced the unchanged mesh.");
    const std::array pressed{std::string_view("interact")};
    region.step(pressed);
    const auto opened = capture(region);
    check(opened.objects.size() == 1 && opened.objects.front().mesh != closed.objects.front().mesh &&
          opened.objects.front().entity_id == closed.objects.front().entity_id &&
          opened.objects.front().textures == closed.objects.front().textures &&
          opened.objects.front().mesh->vertices.size() == 8 && closed.objects.front().mesh->vertices.size() == 4,
          "Opening the gate did not publish an independent two-cell surface under the same identity.");
    const auto& second_cell = opened.objects.front().mesh->vertices.at(4);
    check(std::abs(static_cast<double>(second_cell.position[1]) - region.grid().sample({1, 0}).surface_height_m) < 1e-6,
          "Transferred water height differs from its visible surface.");

    definition.initial_depths_m = {0, 0};
    definition.plan_sha256 = std::string(64, 'c');
    const Region dry(definition);
    SceneSnapshot existing{};
    existing.objects.emplace_back().entity_id = "authored";
    append_region_scene(dry, existing);
    check(existing.objects.size() == 1 && existing.objects.front().entity_id == "authored",
          "A completely dry region emitted a drawable or disturbed authored objects.");
}

void ripple_phase_uses_only_committed_time() {
    RegionDefinition definition{};
    definition.config = {.cells_x = 1, .cells_z = 1, .origin_x_m = -42};
    definition.floor_heights_m = {2};
    definition.initial_depths_m = {.25};
    definition.plan_sha256 = std::string(64, 'e');
    definition.surface_ripples = SurfaceRipples{.5, .25, 12, 90};
    Region region(definition);
    const auto first = capture(region);
    check(first.objects.front().water_ripple_surface && first.water_ripples.has_value(),
        "The selected wave profile did not reach the drawable.");
    const auto start = *first.water_ripples;
    check(std::abs(start.direction[0]) < 1e-6f && start.direction[1] == 1 &&
        start.slope == .25f && std::abs(start.radians_per_metre - 4*std::numbers::pi) < 1e-6 &&
        start.phase_radians == 0,
        "The presentation did not translate the authored ripple parameters.");
    for (unsigned i = 0; i < 3; ++i) region.step();
    const auto quarter = capture(region);
    check(quarter.objects.front().mesh == first.objects.front().mesh &&
        std::abs(quarter.water_ripples->phase_radians - std::numbers::pi/2) < 1e-6 &&
        region.grid().sample({0,0}).depth_m == .25,
        "Advancing only the ripple phase replaced geometry or changed physical depth.");
    Region restored(definition);
    restored.restore(region.save(), 3);
    check(capture(restored).water_ripples->phase_radians == quarter.water_ripples->phase_radians,
        "Cold restoration changed the committed ripple phase.");
    for (unsigned i = 0; i < 9; ++i) restored.step();
    check(capture(restored).water_ripples->phase_radians == start.phase_radians,
        "A complete authored period failed to wrap exactly.");
    definition.surface_ripples->slope = 0;
    const auto zero = capture(Region(definition));
    check(!zero.water_ripples && !zero.objects.front().water_ripple_surface &&
        zero.objects.front().mesh == first.objects.front().mesh,
        "An explicit zero-slope profile altered the legacy projection.");
}

void combined_stream_budget() {
    RegionDefinition definition{};
    definition.config.cells_x = definition.config.cells_z = max_region_side;
    constexpr auto cell_count = max_region_side * max_region_side;
    definition.floor_heights_m.assign(cell_count, 2.0);
    definition.initial_depths_m.assign(cell_count, 0.25);
    definition.plan_sha256 = std::string(64, 'd');
    const Region region(definition);
    auto scene = capture(region);
    scene.camera_world = identity_matrix();
    std::vector<particles::Instance> live(runtime_particle_limits.particles);
    for (std::size_t i = 0; i < live.size(); ++i) {
        live[i].id = i + 1;
        live[i].emitter = i % runtime_particle_limits.emitters + 1;
        live[i].size_m = 0.1f;
        live[i].position_m = {double(i % 32) / 10, double(i / 32) / 10, -6};
        live[i].linear_rgba = {0.1f, 0.4f, 0.6f, 1};
    }
    particles::append_scene_particles(scene, live);
    std::size_t vertices = 0, indices = 0;
    for (const auto& object : scene.objects) {
        check(object.stream_geometry && object.mesh, "Combined projection omitted a streamed mesh.");
        vertices += object.mesh->vertices.size();
        indices += object.mesh->indices.size();
    }
    const auto quad_count = cell_count + live.size();
    check(scene.objects.size() == 1 + runtime_particle_limits.emitters &&
          scene.objects.size() <= render_schedule::max_stream_draws &&
          vertices == quad_count * 4 && indices == quad_count * 6 &&
          vertices * sizeof(MeshVertex) <= render_schedule::stream_vertex_budget &&
          indices * sizeof(std::uint32_t) <= render_schedule::stream_index_budget,
          "Full water and particle projections exceed the shared stream budget.");
}

void terrain_fit_respects_committed_gates() {
    RegionDefinition definition{};
    definition.config={.cells_x=2,.cells_z=1,.origin_x_m=137,.origin_z_m=-20,.relaxation_per_second=0};
    definition.floor_heights_m={4.5,5};
    definition.initial_depths_m={.35,0};
    definition.shore_corner_heights_m={4,4.6,5.4,4.2,4.8,5.6};
    definition.plan_sha256=std::string(64,'e');
    definition.optics=WaterOptics{.extinction_per_m={.8,.4,.15},.scattered_radiance={.03,.12,.22},.follow_terrain=true};
    definition.faces.push_back({{0,0},FaceAxis::x,{0,4.82},"open",1});
    Region region(definition);
    const auto x=138.1,z=-19.5;
    const auto closed=capture(region);
    check(region.sample_world(x,z)->depth_m==0,"A shut face allowed the optical shore to cross it.");
    const std::string_view action="open";
    region.step(std::span{&action,1});
    const auto flooded=region.sample_world(x,z).value();
    check(std::abs(flooded.floor_height_m-4.76)<1e-9 && std::abs(flooded.submersion_at(4.82)-.03)<1e-9 &&
          region.sample_world(138.4,z)->depth_m==0 && region.grid().sample({1,0}).depth_m==0 &&
          std::abs(region.grid().volume_m3()-.35)<1e-9,
          "Terrain fit must clip at the sampled slope without altering cell volume.");
    const auto open=capture(region);
    const auto extends_shore=[](const SceneSnapshot& scene) {
        return std::ranges::any_of(scene.objects.front().mesh->vertices,
            [](const auto& vertex){return vertex.position[0]>1;});
    };
    check(!extends_shore(closed) && extends_shore(open) &&
          open.water_volume->columns[1].stages[3]>closed.water_volume->columns[1].stages[3],
          "Optics and fallback mesh should use the same committed face controls.");
    Region restored(definition);
    restored.restore(region.save(),1);
    check(capture(restored).water_volume->columns==open.water_volume->columns,
          "Restoring the gate must recover the exact fitted projection.");
    definition.faces.front().initial={1,4.86};
    check(Region(definition).sample_world(x,z)->depth_m==0,
          "A sill above the stage must block the fitted margin.");
}
}

void water_sheet_projection_tracks_committed_discharge() {
    using namespace poima::water;
    const RegionDefinition definition{
        .config={.cells_x=1,.cells_z=1}, .floor_heights_m={0}, .initial_depths_m={.25},
        .plan_sha256=std::string(64,'e'),.optics=poima::WaterOptics{{.8,.4,.15},{.03,.12,.22}},
        .storage=StorageDefinition{
            {{"cistern",0,1,2,.9}},
            {{"spill",std::string("cistern"),Cell{0,0},.7,0,20,0,"drain",1,OverflowWeir{1,1.7},
                WaterSheetDefinition{{2,.5},{.5,.5},0}}},
        },
    };
    Region region(definition);
    check(capture(region).water_volume->sheets.empty(),"A closed weir produced a water sheet.");
    const std::string_view action="drain";
    region.step(std::span{&action,1});
    const auto scene=capture(region);
    check(scene.water_volume->sheets.size()==1,"A flowing weir did not produce a water sheet.");
    const auto& sheet=scene.water_volume->sheets.front();
    const auto terrain_level=region.grid().sample({0,0}).surface_height_m;
    const auto drop=.7-terrain_level;
    const auto speed=1.5/std::sqrt(2*drop/9.81);
    const auto flow=1.7*std::pow(.2,1.5);
    check(std::abs(sheet.drop_per_m2*2.25-drop)<1e-12 && std::abs(sheet.launch_speed_m_s-speed)<1e-12 &&
        std::abs(sheet.vertical_depth_m*speed-flow)<1e-12,"The visible sheet missed its landing point or discharge thickness.");
    const auto fallback=std::ranges::find(scene.objects,std::string("water-sheet/spill"),&poima::SceneObject::entity_id);
    check(fallback!=scene.objects.end() && fallback->stream_geometry && fallback->mesh->indices.size()==72,
        "The projected sheet needs a bounded multisample fallback mesh.");
    const auto saved=region.save();
    Region restored(definition);
    restored.restore(saved,1);
    check(capture(restored).water_volume->sheets.front().vertical_depth_m==sheet.vertical_depth_m,
        "Restored discharge changed the projected sheet.");
    region.step(std::span{&action,1});
    check(capture(region).water_volume->sheets.empty(),"Sealing the port left a falling water sheet behind.");
}

void foam_transport_projection_uses_committed_coverage() {
    RegionDefinition profile{};
    profile.config={.cells_x=4,.cells_z=1,.origin_x_m=137,.origin_z_m=-20};
    profile.floor_heights_m={0,0,0,2};
    profile.initial_depths_m={1,1,1,0};
    profile.shore_corner_heights_m.resize(10);
    profile.faces.push_back({{0,0},FaceAxis::x,{.openness=0,.sill_height_m=.5},"open",1});
    profile.plan_sha256=std::string(64,'f');
    profile.optics=WaterOptics{.extinction_per_m={.8,.4,.15},.follow_terrain=true};
    const Region omitted(profile);
    profile.foam_transport=FoamTransport{.max_depth_m=1,.min_froude=.5,.half_life_s=1,.source_strength=0};
    const Region disabled(profile);
    const auto omitted_scene=capture(omitted);
    const auto disabled_scene=capture(disabled);
    check(!omitted_scene.water_volume->shore_foam_transport && !disabled_scene.water_volume->shore_foam_transport &&
          omitted_scene.water_volume->columns==disabled_scene.water_volume->columns,
          "Disabled foam transport changed the legacy water packet.");

    profile.foam_transport->source_strength=1;
    Region region(profile);
    const auto initial=capture(region);
    check(initial.water_volume->shore_foam_transport && initial.water_volume->columns==omitted_scene.water_volume->columns &&
          foam_transport_columns(*initial.water_volume)==0, "A fresh tracer set a visible coverage flag.");
    region.step();
    auto fixture=region.save();
    constexpr double unorm=SceneWaterColumn::foam_coverage_max;
    const std::array amounts{.38127,.49/unorm,.51/unorm,0.};
    const double total=amounts[0]+amounts[1]+amounts[2];
    auto& foam=fixture.at("foam_transport");
    foam["amounts_m"]=amounts;
    foam["last_report"]["before_m3"]=total;
    foam["last_report"]["after_m3"]=total;
    region.restore(fixture,1);
    const auto visible=capture(region);
    const auto& columns=visible.water_volume->columns;
    check(foam_transport_columns(*visible.water_volume)==2 && columns[1].foam_coverage_unorm()==0 &&
          columns[2].foam_coverage_unorm()==1 && columns[3].foam_coverage_unorm()==0,
          "UNORM coverage threshold or dry cell does not agree with the committed tracer.");
    for (std::size_t x=0;x<columns.size();++x) {
        const double observed=columns[x].foam_coverage_unorm()/unorm;
        check(std::abs(observed-amounts[x])<=.5/unorm &&
              (columns[x].flags&0x1fu)==initial.water_volume->columns[x].flags,
              "Quantized concentration was inaccurate or changed terrain flags.");
    }
    check(columns[0].foam_neighbors()==0u && columns[1].foam_neighbors()==2u &&
          columns[2].foam_neighbors()==8u && columns[3].foam_neighbors()==0u,
          "Cross-filtering must stop at closed wet faces and dry cells, with symmetric open faces.");
    const std::string_view open="open";
    region.step(std::span{&open,1});
    const auto open_scene=capture(region);
    const auto& open_columns=open_scene.water_volume->columns;
    check(open_columns[0].foam_neighbors()==2u && open_columns[1].foam_neighbors()==10u &&
          open_columns[2].foam_neighbors()==8u && open_columns[3].foam_neighbors()==0u &&
          region.grid().foam_amount_m({1,0})<1./unorm,
          "Opening a fitted wet gate must enable interpolation independently of measurable tracer transfer.");
    SceneWaterColumn all_wedges{.flags=columns[0].flags|0x1eu};
    check(all_wedges.inactive_wedges()==0xfu && all_wedges.foam_coverage_unorm()==columns[0].foam_coverage_unorm(),
          "A packed tracer interferes with the four active-wedge flags.");
    const auto packed=water_grid_packet(32,31,foam_transport_columns(*visible.water_volume)>0,true,true);
    const auto empty=water_grid_packet(32,31,foam_transport_columns(*initial.water_volume)>0,true,true);
    check((packed&0x3fu)==32u && ((packed>>8u)&0x3fu)==31u && (packed^empty)==(1u<<6u) &&
          (empty&0x30000u)==0x30000u, "The transport flag changed the packed grid dimensions or optical modes.");
}

void continuous_surface_packet_preserves_hydraulic_stages() {
    RegionDefinition definition{};
    definition.config={.cells_x=2,.cells_z=1};
    definition.floor_heights_m={0,0};
    definition.initial_depths_m={.30,.358};
    definition.plan_sha256=std::string(64,'c');
    definition.optics=WaterOptics{.extinction_per_m={.8,.4,.15},.follow_terrain=true};
    definition.shore_corner_heights_m.resize(6);
    const auto legacy=capture(Region(definition));
    const auto& old=legacy.water_volume->columns;
    check(!old[0].continuous_surface() && !old[1].continuous_surface() &&
          old[0].stages[1]==.30f && old[1].stages[3]==.358f,
          "Optics omission changed the original fitted water packet.");
    definition.optics->continuous_surface=WaterContinuousSurface{.max_stage_step_m=.08};
    const auto fitted=capture(Region(definition));
    const auto& columns=fitted.water_volume->columns;
    check(columns[0].continuous_surface() && columns[1].continuous_surface() &&
          columns[0].stage_m==old[0].stage_m && columns[1].stage_m==old[1].stage_m &&
          columns[0].stages[1]==.329f && columns[1].stages[3]==.329f &&
          columns[0].swell_corners[1]==columns[1].swell_corners[0] &&
          columns[0].swell_corners[2]==columns[1].swell_corners[3],
          "Adjacent open surfaces did not pack a common edge with the original hydraulic stages.");
    const auto& mesh=*fitted.objects.front().mesh;
    check(mesh.indices.size()==48,"A continuous pair must emit sixteen fully wet half-wedges.");
    check(std::ranges::count_if(mesh.vertices,[](const auto& vertex) {
        return vertex.position==std::array{1.f,.329f,.5f};
    })==4,"Fallback water mesh did not place both half-wedges at the shared packet midpoint.");
    definition.faces.push_back({{0,0},FaceAxis::x,{.openness=0}});
    const auto gated=capture(Region(definition));
    check(gated.water_volume->columns[0].stages[1]==.30f &&
          gated.water_volume->columns[1].stages[3]==.358f,
          "A closed gate forced equal rendered elevations.");
    definition.faces.clear();
    definition.optics->continuous_surface->max_stage_step_m=.04;
    const auto drop=capture(Region(definition));
    check(drop.water_volume->columns[0].stages[1]==.30f &&
          drop.water_volume->columns[1].stages[3]==.358f,
          "A step above the selected bound forced equal rendered elevations.");
}

void style_flow_and_continuity_use_independent_packet_bits() {
    RegionDefinition definition{};
    definition.floor_heights_m={0,0};
    definition.initial_depths_m={.30,.358};
    definition.plan_sha256=std::string(64,'d');
    definition.optics=WaterOptics{.extinction_per_m={.8,.4,.15},.follow_terrain=true};
    definition.shore_corner_heights_m.resize(6);
    definition.currents=WaterCurrents{.max_speed_m_s=6,.min_depth_m=.02};
    definition.foam_transport=FoamTransport{.max_depth_m=1,.min_froude=.5,.half_life_s=1,.source_strength=1};
    for (bool along_z : {false,true}) for (bool continuous : {false,true}) for (bool styled : {false,true}) {
        definition.config={.cells_x=along_z ? 1u : 2u,.cells_z=along_z ? 2u : 1u};
        definition.optics->continuous_surface=continuous ? std::optional{WaterContinuousSurface{.08}} : std::nullopt;
        definition.optics->foam_surface=styled ? std::optional{WaterFoamSurface{.26,.48}} : std::nullopt;
        Region region(definition);
        region.step();
        auto fixture=region.save();
        auto& foam=fixture.at("foam_transport");
        foam["amounts_m"]={.02,0};
        foam["last_report"]["before_m3"]=.02;
        foam["last_report"]["after_m3"]=.02;
        region.restore(fixture,1);
        const auto scene=capture(region);
        const auto& column=scene.water_volume->columns[0];
        check(column.continuous_surface()==continuous && scene.water_volume->optics.foam_surface.has_value()==styled &&
              scene.water_volume->optics.foam_surface==definition.optics->foam_surface &&
              column.foam_coverage_unorm()>0 && column.foam_neighbors()==(along_z ? 4u : 2u),
              "Style or continuous surface changed independent geometry, coverage or wet-face selectors.");
        if (!styled) {
            check(column.foam_flow_bias_bits()==0,"Unstyled foam unexpectedly packed a flow bias.");
        } else {
            const auto flow=region.current_at({0,0},.5,.5);
            const double a=std::abs(flow[0]),b=std::abs(flow[2]);
            const double exact=(a-b)/(.5+a+b);
            const auto bits=column.foam_flow_bias_bits();
            const int decoded=bits>=32u ? static_cast<int>(bits)-64 : static_cast<int>(bits);
            check((along_z ? decoded<0 : decoded>0) && std::abs(decoded)<=31 &&
                  std::abs(double(decoded)/31-exact)<=.5/31,
                  "Styled foam flow bias overlapped the geometry bit or exceeded its quantization tolerance.");
        }
    }
}

int main() {
    try {
        uneven_bed_and_footprint();
        gate_and_dry_state();
        ripple_phase_uses_only_committed_time();
        combined_stream_budget();
        terrain_fit_respects_committed_gates();
        water_sheet_projection_tracks_committed_discharge();
        foam_transport_projection_uses_committed_coverage();
        continuous_surface_packet_preserves_hydraulic_stages();
        style_flow_and_continuity_use_independent_packet_bits();
        RegionDefinition profile{};
        profile.config={.cells_x=2,.cells_z=1,.origin_x_m=137,.origin_z_m=-20};
        profile.floor_heights_m={4,5};
        profile.initial_depths_m={2,0};
        profile.plan_sha256=std::string(64,'a');
        profile.optics=poima::WaterOptics{{.8,.4,.15},{.03,.12,.22}};
        Region optical(profile);
        const auto media=capture(optical);
        check(media.water_volume && media.objects.front().water_region_surface &&
              media.water_volume->origin_m==std::array{137.,4.,-20.} &&
              media.water_volume->columns==std::vector{poima::SceneWaterColumn{0,2},poima::SceneWaterColumn{1,1}},
              "Volume presentation must include both the wet column and the dry terrain bed.");
        std::cout << "Water scene checks passed, including the combined water and particle stream budget.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
