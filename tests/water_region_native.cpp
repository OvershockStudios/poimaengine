// SPDX-License-Identifier: Apache-2.0
#include "poima/water_region.hpp"
#include "water_asset.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <numbers>
#include <stdexcept>
#include <string>

namespace {

using Json = nlohmann::json;
using namespace std::string_view_literals;
using poima::water::FaceAxis;
using poima::water::Region;
using poima::water::RegionDefinition;
using poima::water::SurfaceRipples;

constexpr std::array toggle{"use.sluice"sv};
constexpr std::array repeated_toggle{"ignored"sv, "use.sluice"sv, "use.sluice"sv};

void require(bool condition, const char* message) {
    if (!condition)
        throw std::runtime_error(message);
}

template<class Exception, class Operation>
void rejects(Operation operation, const char* message) {
    try {
        operation();
    } catch (const Exception&) {
        return;
    }
    throw std::runtime_error(message);
}

RegionDefinition canal() {
    return {
        .config = {.cells_x = 4, .cells_z = 2, .origin_x_m = 20, .origin_z_m = -10},
        .floor_heights_m = {.2, 0, -.25, -.5, 0, .1, -.2, -.5},
        .initial_depths_m = {1, 1.2, 0, 0, 1.2, 1.1, 0, 0},
        .faces = {
            {{1, 1}, FaceAxis::x, {0, .55}, "use.sluice", .75},
            {{2, 1}, FaceAxis::x, {.3, -.15}, "", 1},
            {{1, 0}, FaceAxis::x, {0, .5}, "use.sluice", .5},
        },
        .exchanges = {{{3, 0}, 0, .24}, {{0, 0}, .6, 0}},
        .plan_sha256 = std::string(64, 'a'),
    };
}

void local_foam_bathymetry_preserves_cooked_water() {
    using namespace poima::water;
    const std::string terrain_pin(64,'1');
    const std::vector<TileBinding> tiles{{std::string(32,'2'),std::string(64,'3')}};
    std::array<float,81> heights{};
    // This terrain node is between the coarse grid's centers and corners.
    constexpr unsigned fine_center=3*9+3;
    heights[fine_center]=-3;
    const std::array<double,3> origin{20,40,-30};
    const poima::terrain::Heightfield terrain({9,9,8,origin},heights);
    const Json grid{{"cells_x",2},{"cells_z",2},{"cell_size_m",4.0},
        {"origin_x_m",20.0},{"origin_z_m",-30.0},{"relaxation_per_second",6.0}};
    const Json optics{{"extinction_per_m",{.1,.1,.1}},{"scattered_radiance",{.2,.2,.2}},
        {"follow_terrain",true},{"shore_foam",{{"depth_m",2.0},{"opacity",.8}}}};
    Json parameters{{"grid",grid},{"optics",optics},{"initial_depths_m",{1.0,1.0,1.0,1.0}}};
    const auto cook=[&](const Json& request) { return compile_region_asset(request,terrain,terrain_pin,tiles); };
    const Json legacy{{"format","poima.water.region"},{"version",10},{"terrain_recipe_sha256",terrain_pin},
        {"tiles",Json::array({{{"entity",tiles[0].entity},{"asset",tiles[0].asset}}})},
        {"grid",grid},{"optics",optics},{"initial_depths_m",{1.0,1.0,1.0,1.0}},
        {"floor_heights_m",std::vector<double>(4,40.0)},{"shore_corner_heights_m",std::vector<double>(9,40.0)},
        {"faces",Json::array()},{"exchanges",Json::array()}};
    const auto stock_bytes=cook(parameters);
    require(stock_bytes==legacy.dump(),"Omitted foam bathymetry changed the v10 water bytes.");
    parameters["foam_bathymetry"]={{"origin_x_m",21.0},{"origin_z_m",-29.0},{"spacing_m",1.0},
        {"fade_m",2.0},{"samples_x",5},{"samples_z",5}};
    const auto patched_bytes=cook(parameters);
    auto comparable=Json::parse(patched_bytes);
    require(comparable.at("version")==30,"Cooked foam bathymetry has the wrong artifact version.");
    comparable["version"]=10;
    comparable.erase("foam_bathymetry");
    require(comparable.dump()==stock_bytes,"Patched water changed fields outside its visual payload.");

    const Region stock(decode_region_asset(stock_bytes).definition);
    const Region patched(decode_region_asset(patched_bytes).definition);
    require(patched.foam_bed()!=nullptr,"Cooked water lost its foam bed.");
    const auto& bed=*patched.foam_bed();
    const auto check_entry=[&](double x,double z) {
        const auto a=stock.surface_entry({x,45,z},{x,35,z});
        const auto b=patched.surface_entry({x,45,z},{x,35,z});
        require(a && b && a->cell && b->cell && a->cell->x==b->cell->x && a->cell->z==b->cell->z &&
            a->fraction==b->fraction && a->position_m==b->position_m && a->normal==b->normal &&
            a->position_m[1]==41,"Visual bathymetry changed the finite optical entry.");
        const auto legacy_depth=stock.foam_depth_reference(*a);
        const auto visual_depth=patched.foam_depth_reference(*b);
        require(legacy_depth && visual_depth,"Local entry lacks a foam reference.");
        return std::array{*legacy_depth,*visual_depth};
    };
    const auto center=check_entry(23,-27);
    require(center[0].depth_m==1 && center[0].depth_eligible && center[1].depth_m==4 &&
        !center[1].depth_eligible && center[1].bathymetry_weight==1,"Fine center depth or eligibility differs.");
    const auto fade=check_entry(22.5,-27);
    require(std::abs(fade[1].visual_bed_height_m-38.734375)<1e-10 &&
        fade[1].bathymetry_weight==.84375,"Fine bed is not smoothly blended across the fade.");
    const auto edge=check_entry(21,-27);
    require(edge[1].bathymetry_weight==0 && edge[1].depth_m==edge[0].depth_m,
        "Foam bathymetry changed the exact patch edge.");
    require(!patched.surface_entry({19,45,-26},{19,35,-26}),"Foam bathymetry created a water entry.");

    auto moved=bed;
    moved.origin_x_m+=1000;
    moved.origin_z_m-=2000;
    for(auto& height:moved.heights_mm) height+=12500;
    require(pack_foam_bed(moved,{1020,52.5,-2030})==pack_foam_bed(bed,origin) &&
        sample_foam_bed(moved,1023,-2027,52.5)==sample_foam_bed(bed,23,-27,40)+12.5,
        "Translated and relocated foam bathymetry changed the local packet or depth.");

    for (float hump:{.75f,1.0f,1.25f}) {
        auto raised=heights;
        raised[fine_center]=hump;
        const poima::terrain::Heightfield raised_terrain({9,9,8,origin},raised);
        const auto raised_bytes=compile_region_asset(parameters,raised_terrain,terrain_pin,tiles);
        const Region raised_region(decode_region_asset(raised_bytes).definition);
        const auto entry=raised_region.surface_entry({23,45,-27},{23,35,-27});
        const auto base_entry=stock.surface_entry({23,45,-27},{23,35,-27});
        require(entry && base_entry && entry->position_m==base_entry->position_m &&
            entry->fraction==base_entry->fraction && entry->normal==base_entry->normal,
            "An emerged fine bed altered a coarse water entry.");
        const auto foam=raised_region.foam_depth_reference(*entry);
        const bool emerged=hump>=1;
        require(foam && foam->bathymetry_weight==1 && foam->visual_bed_height_m==40+hump &&
            foam->depth_m==std::max(0.f,1-hump) && foam->emerged_bed==emerged &&
            foam->depth_eligible==!emerged,"Shallow, equal or emerged fine bed has incorrect foam eligibility.");
    }

    auto invalid=parameters;
    invalid["foam_bathymetry"]["origin_x_m"]=19;
    rejects<std::invalid_argument>([&]{cook(invalid);},"Out-of-grid foam bathymetry was cooked.");
    invalid=parameters;
    invalid["foam_bathymetry"]["spacing_m"]=std::numeric_limits<double>::infinity();
    rejects<std::invalid_argument>([&]{cook(invalid);},"Nonfinite patch spacing was cooked.");
    auto corrupt=Json::parse(patched_bytes);
    corrupt["foam_bathymetry"]["heights_mm"][0]=nullptr;
    rejects<std::invalid_argument>([&]{decode_region_asset(corrupt.dump());},
        "An invalid cooked foam bathymetry sample was decoded.");
}

void flood_through_authored_actions() {
    const auto definition = canal();
    Region original(definition);
    const auto initial = original.save();
    require(original.plan_sha256() == definition.plan_sha256 && !original.last_report(), "Initial region pin or receipt differs.");
    require(original.face_rules().front().cell.z == 0, "Rules are not in canonical order.");
    for (int tick = 0; tick < 45; ++tick) {
        const auto result = original.step();
        require(std::abs(result.supplied_m3 - .01) < 1e-14 && result.drained_m3 == 0,
                "Metered water did not run each tick, or a drain acted on a dry cell.");
    }
    require(original.grid().sample({2, 0}).depth_m == 0 && original.grid().sample({2, 1}).depth_m == 0,
            "Water leaked through the closed sluices.");
    original.step(repeated_toggle);
    require(original.grid().face({1, 0}, FaceAxis::x).openness == .5 &&
            original.grid().face({1, 1}, FaceAxis::x).openness == .75 &&
            original.grid().face({2, 1}, FaceAxis::x).openness == .3,
            "Repeated edges toggled a rule twice, or altered an unrelated face.");
    require(original.grid().sample({2, 0}).depth_m > 0 && original.grid().sample({2, 1}).depth_m > 0 &&
            original.grid().sample({3, 0}).depth_m == 0, "Flow did not cross exactly one boundary on its first tick.");
    original.step();
    require(original.grid().face({1, 0}, FaceAxis::x).openness == .5, "A held gate was closed without a pressed edge.");
    require(original.grid().sample({3, 0}).depth_m > 0 && original.last_report()->drained_m3 == 0,
            "A drain consumed newly arrived flow before its next tick.");
    original.step();
    require(original.last_report()->drained_m3 > 0, "Metered drain did not observe its available water.");
    const auto checkpoint = original.save();
    require(checkpoint.at("action_face_openness") == Json::array({.5, .75}), "Canonical action face snapshot differs.");

    auto reordered = definition;
    std::reverse(reordered.faces.begin(), reordered.faces.end());
    std::reverse(reordered.exchanges.begin(), reordered.exchanges.end());
    Region replay(reordered);
    replay.restore(Json::parse(checkpoint.dump()), original.grid().tick());
    require(replay.save() == checkpoint, "Serialized checkpoint did not round-trip.");
    for (int tick = 0; tick < 110; ++tick) {
        const auto actions = tick == 24 || tick == 65 ? std::span<const std::string_view>{toggle} : std::span<const std::string_view>{};
        original.step(actions);
        replay.step(actions);
        require(original.save() == replay.save(), "Continued water state or receipts diverged.");
        if (tick == 24)
            require(original.grid().face({1, 0}, FaceAxis::x).openness == 0 &&
                    original.grid().face({1, 1}, FaceAxis::x).openness == 0, "A new edge did not close both sluices.");
    }
    replay.restore(initial, 0);
    require(replay.save() == initial && !replay.last_report(), "Restoring the original tick left dynamic state behind.");
}

void invalid_definitions_are_rejected() {
    auto bad = canal();
    bad.plan_sha256.front() = 'A';
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Malformed plan pin was accepted.");
    bad = canal();
    bad.config.cells_x = poima::water::max_region_side + 1;
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Oversized region was accepted.");
    bad = canal();
    bad.faces.resize(poima::water::max_region_faces + 1, bad.faces.front());
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Too many faces were accepted.");
    bad = canal();
    bad.exchanges.resize(poima::water::max_region_exchanges + 1, bad.exchanges.front());
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Too many exchanges were accepted.");
    bad = canal();
    bad.faces.push_back(bad.faces.front());
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Duplicate face was accepted.");
    bad = canal();
    bad.faces.front().action = "Use Sluice";
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "An unknown action syntax was accepted.");
    bad = canal();
    bad.faces.front().action_openness = std::numeric_limits<double>::quiet_NaN();
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "NaN face openness was accepted.");
    bad = canal();
    bad.exchanges.push_back(bad.exchanges.front());
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "Duplicate exchange was accepted.");
    bad = canal();
    bad.exchanges.front().drain_m3_per_second = 1'000'001;
    rejects<std::invalid_argument>([&] { const Region region(bad); }, "An invalid exchange was accepted.");
}

void foam_transport_state_restores_atomically() {
    auto definition = canal();
    const Region unfitted(definition);
    definition.foam_transport = poima::water::FoamTransport{2., .05, 1., 0.};
    const Region disabled(definition);
    require(!disabled.grid().foam() && disabled.save() == unfitted.save(),
        "Zero foam source strength changed the unfitted native region.");
    definition.foam_transport.reset();
    definition.optics = poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true};
    definition.shore_corner_heights_m.assign(15, 0);
    const auto legacy_definition = definition;
    definition.foam_transport = poima::water::FoamTransport{2., .05, 1., .5};
    Region legacy(legacy_definition), original(definition), restored(definition);
    const auto initial = original.save();
    require(initial.at("version") == 8 && !legacy.save().contains("foam_transport"),
        "Foam transport changed legacy snapshot membership.");
    auto initial_without_foam = initial;
    initial_without_foam.erase("foam_transport");
    initial_without_foam["version"] = 1;
    require(initial_without_foam == legacy.save(), "Foam transport changed the legacy fields at tick zero.");
    restored.restore(Json::parse(initial.dump()), 0);
    require(restored.save() == initial, "Cold restore changed the zero foam state.");

    original.step(toggle);
    legacy.step(toggle);
    auto checkpoint = original.save();
    auto& state = checkpoint.at("foam_transport");
    // Seed a valid checkpoint independently of the production threshold.
    state["amounts_m"] = Json::array({.25,0.,0.,0.,0.,0.,0.,0.});
    state["last_report"] = {{"before_m3",.25},{"generated_m3",0.},{"drained_m3",0.},
        {"decayed_m3",0.},{"discarded_m3",0.},{"after_m3",.25}};
    original.restore(checkpoint, 1);
    restored.restore(Json::parse(checkpoint.dump()), 1);
    require(restored.save() == checkpoint && restored.grid().foam_amount_m({0,0}) == .25,
        "Cold restore lost the committed foam tracer or its receipt.");

    const auto reject_restore = [&](const Json& incompatible, std::uint64_t tick) {
        rejects<std::invalid_argument>([&] { restored.restore(incompatible, tick); }, "Malformed foam state was accepted.");
        require(restored.save() == checkpoint, "Rejected foam restore changed the committed region.");
    };
    auto bad = checkpoint;
    bad.erase("foam_transport");
    reject_restore(bad, 1);
    bad = checkpoint;
    bad["foam_transport"]["amounts_m"][0] = 1'000'001;
    reject_restore(bad, 1);
    bad = checkpoint;
    bad["foam_transport"]["last_report"]["after_m3"] = .5;
    reject_restore(bad, 1);
    bad = initial;
    bad["foam_transport"] = state;
    reject_restore(bad, 0);
    rejects<std::invalid_argument>([&] { legacy.restore(checkpoint, 1); }, "Legacy plan accepted a foam snapshot.");

    for (int tick=0; tick<30; ++tick) {
        original.step();
        restored.step();
        legacy.step();
        auto state_with_foam = restored.save();
        require(state_with_foam == original.save(), "Restored foam diverged on continuation.");
        state_with_foam.erase("foam_transport");
        state_with_foam["version"] = 1;
        require(state_with_foam == legacy.save(), "Foam transport changed the coupled water flow.");
    }
    restored.restore(initial, 0);
    require(restored.save() == initial, "Restoring tick zero did not clear foam history.");
}

void surface_ripples_are_frozen_presentation_data() {
    auto definition = canal();
    const SurfaceRipples profile{8, .4, 3600, 180};
    Region plain(definition);
    definition.surface_ripples = profile;
    Region rippled(definition);
    require(!plain.surface_ripples() && rippled.surface_ripples() == profile,
            "Water surface ripple selection changed at construction.");
    definition.surface_ripples = SurfaceRipples{.10, 0, 8, -180};
    Region zero_slope(definition);
    require(zero_slope.surface_ripples() == definition.surface_ripples && rippled.surface_ripples() == profile,
            "The frozen ripple profile changed with the authored definition or dropped zero slope.");
    for (const auto& settings : std::array{
            SurfaceRipples{.09, 0, 8, 0}, SurfaceRipples{8.1, 0, 8, 0},
            SurfaceRipples{1, -.01, 8, 0}, SurfaceRipples{1, .41, 8, 0},
            SurfaceRipples{1, 0, 7, 0}, SurfaceRipples{1, 0, 3601, 0},
            SurfaceRipples{1, 0, 8, -181}, SurfaceRipples{1, 0, 8, 181},
            SurfaceRipples{1, std::numeric_limits<double>::quiet_NaN(), 8, 0}}) {
        definition.surface_ripples = settings;
        rejects<std::invalid_argument>([&] { const Region region(definition); },
            "Out-of-bounds ripple settings reached a frozen water region.");
    }
    definition.surface_ripples = profile;
    // A shared synthetic plan pin isolates the physical data from styling.
    for (int tick = 0; tick < 65; ++tick) {
        const auto actions = tick == 12 ? std::span<const std::string_view>{toggle} : std::span<const std::string_view>{};
        plain.step(actions);
        rippled.step(actions);
        require(plain.save() == rippled.save(), "Ripple settings changed the water simulation or save layout.");
    }
    Region restored(definition);
    restored.restore(rippled.save(), rippled.grid().tick());
    require(restored.grid().tick() == 65 && restored.surface_ripples() == profile &&
            restored.save() == rippled.save(), "Cold restore changed the committed water tick or profile.");
}

void restore_and_step_are_atomic() {
    Region original(canal());
    const auto initial = original.save();
    original.step(toggle);
    const auto intact = original.save();
    const auto check_bad_restore = [&](const Json& incompatible, std::uint64_t tick) {
        rejects<std::invalid_argument>([&] { original.restore(incompatible, tick); }, "Invalid snapshot data was accepted.");
        require(original.save() == intact, "Rejected snapshot modified the region.");
    };
    check_bad_restore(intact, 2);
    auto bad = intact;
    bad["plan_sha256"] = std::string(64, 'b');
    check_bad_restore(bad, 1);
    bad = intact;
    bad["tick"] = 1.0;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["unexpected"] = false;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["depths_m"] = Json::array();
    check_bad_restore(bad, 1);
    bad = intact;
    bad["depths_m"][0] = true;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["depths_m"][0] = std::numeric_limits<double>::infinity();
    check_bad_restore(bad, 1);
    bad = intact;
    bad["action_face_openness"][0] = .2;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["last_report"]["volume_after_m3"] = 0;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["last_report"]["volume_before_m3"] = 0;
    check_bad_restore(bad, 1);
    bad = intact;
    bad["last_report"] = nullptr;
    check_bad_restore(bad, 1);
    bad = initial;
    bad["depths_m"][0] = 0;
    check_bad_restore(bad, 0);
    bad = initial;
    bad["action_face_openness"][0] = .5;
    check_bad_restore(bad, 0);

    Region overflowing({
        .config = {.cells_x = 2, .cells_z = 1, .cell_size_m = .01},
        .floor_heights_m = {0, 0},
        .initial_depths_m = {850'000, 0},
        .faces = {{{0, 0}, FaceAxis::x, {0, 0}, "use.sluice", 1}},
        .exchanges = {{{0, 0}, 600, 0}},
        .plan_sha256 = std::string(64, 'c'),
    });
    overflowing.step();
    const auto before_overflow = overflowing.save();
    rejects<std::overflow_error>([&] { overflowing.step(toggle); }, "Grid overflow did not reject the gated tick.");
    require(overflowing.save() == before_overflow && overflowing.grid().face({0, 0}, FaceAxis::x).openness == 0,
            "Failed tick did not restore actual gate state and the prior receipt.");
}

void swell_shares_cell_edges_and_restores_phase() {
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=1,.origin_x_m=20,.origin_z_m=-10,.relaxation_per_second=0},
        .floor_heights_m={0,0},.initial_depths_m={1,1},.plan_sha256=std::string(64,'d'),
        .optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true},
        .shore_corner_heights_m={0,0,0,0,0,0},
        .surface_swell={{4,.2,64,0}},
    };
    Region live(definition);
    const double amplitude=.4/std::numbers::pi;
    // Near-Z wedge has offsets of 0 and A along the edge and A/sqrt(2)
    // at its center. A horizontal sweep enters the rising surface.
    const auto y=1+amplitude*(.4+.2*(std::numbers::sqrt2-1));
    const auto sloped=live.surface_entry({20.3,y,-9.8},{20.5,y,-9.8});
    const auto dx=amplitude,dz=amplitude*(std::numbers::sqrt2-1);
    const auto scale=1/std::hypot(dx,1.,dz);
    require(sloped && sloped->cell && sloped->cell->x==0 && sloped->cell->z==0 && std::abs(sloped->fraction-.5)<1e-12 &&
        std::abs(sloped->normal[0]+dx*scale)<1e-13 && std::abs(sloped->normal[2]+dz*scale)<1e-13 &&
        std::abs(sloped->normal[1]-scale)<1e-13 &&
        !live.surface_entry({20.5,y,-9.8},{20.3,y,-9.8}),"A fitted swell entry or its normal differs.");
    const auto at_border=live.sample_world(21,-9.65);
    require(std::abs(at_border->surface_height_m-(1+amplitude))<1e-13,"Swell crest differs at the shared edge.");
    for (double x : {21-1e-8,21+1e-8})
        require(std::abs(live.sample_world(x,-9.65)->surface_height_m-at_border->surface_height_m)<2e-9,
            "Shared water edge is discontinuous.");
    for (int tick=0;tick<32;++tick) live.step();
    require(std::abs(live.sample_world(21,-9.65)->surface_height_m-(1-amplitude))<1e-13 &&
            live.grid().volume_m3()==2.0,"Swell did not reverse cleanly over the static volume.");
    Region cold(definition);
    cold.restore(live.save(),32);
    std::optional<std::array<double,3>> a,b;
    const auto first=live.sample_world(20.4,-9.8,&a);
    const auto restored=cold.sample_world(20.4,-9.8,&b);
    require(a && a==b && first->surface_height_m==restored->surface_height_m,
        "Cold-restored position or normal differs from the committed wave.");
    const auto live_entry=live.surface_entry({20.4,2,-9.8},{20.4,0,-9.8});
    const auto restored_entry=cold.surface_entry({20.4,2,-9.8},{20.4,0,-9.8});
    require(live_entry && restored_entry && live_entry->position_m==restored_entry->position_m &&
        live_entry->normal==restored_entry->normal && std::abs(live_entry->normal[1]-(*a)[1])<1e-14,
        "Cold-restored crossings do not match the saved swell phase.");

    definition.surface_swell[0].wavelength_m=3.99;
    rejects<std::invalid_argument>([&] { (void)Region(definition); },"Undersampled swell was admitted.");
    definition.surface_swell[0]={80,.2,64,0};
    rejects<std::invalid_argument>([&] { (void)Region(definition); },"Excessive swell amplitude was admitted.");
    definition.surface_swell[0]={4,.2,64,0};
    definition.optics.reset();
    definition.shore_corner_heights_m.clear();
    rejects<std::invalid_argument>([&] { (void)Region(definition); },"Swell without fitted optics was admitted.");
}

void offshore_joins_only_the_selected_edge() {
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=2,.origin_x_m=20,.origin_z_m=-10,.relaxation_per_second=0},
        .floor_heights_m={0,0,0,0},.initial_depths_m={1.125,.875,1.25,.75},
        .plan_sha256=std::string(64,'e'),
        .optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true},
        .shore_corner_heights_m={0,0,0,0,0,0,0,0,0},
        .surface_swell={{4,.2,64,0}},
    };
    struct Shore {
        poima::WaterEdge edge;
        double x,z,dx,dz;
        bool outside_at_edge;
    };
    constexpr std::array shores{
        Shore{poima::WaterEdge::min_z,20.4,-10,0,-1,false},
        Shore{poima::WaterEdge::max_x,22,-9.6,1,0,true},
        Shore{poima::WaterEdge::max_z,20.4,-8,0,1,true},
        Shore{poima::WaterEdge::min_x,20,-9.6,-1,0,false},
    };
    for (const auto& shore : shores) {
        definition.optics->offshore=poima::WaterOffshore{shore.edge,1,20};
        Region region(definition);
        for (int phase=0;phase<2;++phase) {
            constexpr double epsilon=1e-7;
            const auto inside=region.sample_world(shore.x-shore.dx*epsilon,shore.z-shore.dz*epsilon);
            require(inside && std::abs(inside->surface_height_m-1)<epsilon,
                "Fitted water does not meet its offshore boundary.");
            require(!region.offshore_levels(shore.x-shore.dx*epsilon,shore.z-shore.dz*epsilon) &&
                region.offshore_levels(shore.x,shore.z).has_value()==shore.outside_at_edge,
                "The grid and offshore water disagree on boundary ownership.");
            const double x=shore.x+shore.dx*1e4,z=shore.z+shore.dz*1e4;
            const auto entry=region.surface_entry({x,2,z},{x,0,z});
            require(entry && !entry->cell && entry->normal==std::array{0.,1.,0.} &&
                entry->position_m==std::array{x,1.,z} && entry->fraction==.5,
                "The offshore entry differs from the shared medium plane.");
            require(region.offshore_levels(x,z)==std::optional(std::array{-19.,1.}) &&
                region.submersion_at(x,.75,z)==.25 && region.submersion_at(x,-20,z)==0 &&
                region.submersion_at(x,1,z)==0 &&
                !region.offshore_levels(shore.x-shore.dx*1e4,shore.z-shore.dz*1e4),
                "Offshore depth or directional ownership is incorrect.");
            for (int tick=0;tick<32;++tick) region.step();
        }
        require(region.grid().volume_m3()==4, "Offshore water changed the conserved local volume.");
    }

    auto invalid=definition;
    invalid.optics->follow_terrain=false;
    invalid.shore_corner_heights_m.clear();
    invalid.surface_swell.clear();
    rejects<std::invalid_argument>([&] { (void)Region(invalid); }, "An unfitted offshore edge was accepted.");
    invalid=definition;
    invalid.optics->offshore->depth_m=.01;
    rejects<std::invalid_argument>([&] { (void)Region(invalid); }, "An out-of-range offshore depth was accepted.");
}

void surface_segments_cross_cells_and_clip_to_the_wet_bed() {
    RegionDefinition definition{
        .config={.cells_x=4,.cells_z=4,.origin_x_m=17,.origin_z_m=-12,.relaxation_per_second=0},
        .floor_heights_m=std::vector<double>(16,0),.initial_depths_m=std::vector<double>(16,0),
        .plan_sha256=std::string(64,'f'),
    };
    definition.initial_depths_m[5]=.125;
    Region region(definition);
    for (bool reverse : {false,true}) {
        const std::array<double,3> a{16,.75,-13},b{21,-.5,-8};
        const auto hit=region.surface_entry(reverse ? std::array{b[0],a[1],b[2]} : a,
            reverse ? std::array{a[0],b[1],a[2]} : b);
        require(hit && hit->cell && hit->cell->x==1 && hit->cell->z==1 && hit->fraction==.5 &&
            hit->position_m==std::array{18.5,.125,-10.5},"A diagonal sweep missed the isolated wet cell.");
    }
    require(!region.surface_entry({16,.75,-11.25},{21,-.5,-11.25}) &&
        !region.surface_entry({18.5,0,-10.5},{18.5,.5,-10.5}),"An empty column or upward exit reported an entry.");
    const auto boundary=region.surface_entry({18,1,-10.75},{18,.125,-10.75});
    require(boundary && boundary->fraction==1 && boundary->cell && boundary->cell->x==1 && boundary->cell->z==1,
        "An endpoint entry on a shared grid edge was lost.");

    definition.config.cells_x=definition.config.cells_z=1;
    definition.floor_heights_m={.4};
    definition.initial_depths_m={.2};
    definition.optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true};
    definition.shore_corner_heights_m={1,1,0,0};
    Region shore(definition);
    const auto wet=shore.surface_entry({17.5,1,-11.1},{17.5,0,-11.1});
    require(wet && std::abs(wet->position_m[1]-.6)<1e-13 &&
        !shore.surface_entry({17.5,1,-11.9},{17.5,0,-11.9}),
        "Fitted water failed to clip the stage against its local bed.");
}

void continuous_water_fans_share_wet_edges_and_preserve_barriers() {
    using namespace poima::water;
    const auto near=[](double a,double b){return std::abs(a-b)<2e-12;};
    RegionDefinition definition{
        .config = {.cells_x=2,.cells_z=2,.relaxation_per_second=0},
        .floor_heights_m={0,0,0,0}, .initial_depths_m={1,1.2,1.1,1.3},
        .faces={{{0,0},FaceAxis::x,{0,{}},"use.sluice",1}},
        .plan_sha256=std::string(64,'a'),
        .optics=poima::WaterOptics{.extinction_per_m={1,1,1},.scattered_radiance={0,0,0},
            .follow_terrain=true,.continuous_surface=poima::WaterContinuousSurface{.31}},
        .shore_corner_heights_m={0,0,0,0,0,0,0,0,0},
    };
    Region patched(definition);
    auto legacy_definition=definition;
    legacy_definition.optics->continuous_surface.reset();
    Region legacy(legacy_definition);
    const auto fan=[&](Cell at) { return patched.presentation_bed(at).continuous.value(); };
    const auto left=fan({0,0}),right=fan({1,0}),southwest=fan({0,1}),southeast=fan({1,1});
    require(left.corners_m[2]==right.corners_m[3] && right.corners_m[3]==southwest.corners_m[1] &&
        southwest.corners_m[1]==southeast.corners_m[0] && near(left.corners_m[2],1.15),
        "Four-way wet corner did not use the same open-link component on each side.");
    require(left.midpoints_m[1]==1 && right.midpoints_m[3]==1.2,
        "An alternate corner path flattened the closed face's own midpoint.");
    require(southwest.midpoints_m[1]==southeast.midpoints_m[3] && near(southwest.midpoints_m[1],1.2),
        "An open wet edge did not share the same committed midpoint.");
    for(double z:{.125,.5,.875,1.125,1.5,1.875}) {
        const auto point=patched.sample_world(1,z);
        const auto hit=patched.surface_entry({1,2,z},{1,0,z});
        require(point && hit && near(point->surface_height_m,hit->position_m[1]),
            "A vertical entry did not agree with the point query at a half-open shared edge.");
    }
    for(double offset:{-.00001,.00001}) {
        std::optional<std::array<double,3>> sampled_normal;
        const auto point=patched.sample_world(1+offset,1.75,&sampled_normal);
        const auto hit=patched.surface_entry({1+offset,2,1.75},{1+offset,0,1.75});
        require(point && hit && sampled_normal && near(point->surface_height_m,hit->position_m[1]) &&
            near((*sampled_normal)[0],hit->normal[0]) && near((*sampled_normal)[1],hit->normal[1]) &&
            near((*sampled_normal)[2],hit->normal[2]),"Half-wedge entry and point normals do not agree.");
    }
    require(patched.fitted_bed({0,0}).stages_m==legacy.fitted_bed({0,0}).stages_m,
        "The presentation profile changed the hydraulic fan.");
    const std::array<std::array<double,3>,3> axes{{{.25,0,0},{0,.25,0},{0,0,.25}}};
    const auto body=patched.displaced_by_box({1,1.05,1.25},axes);
    const auto control=legacy.displaced_by_box({1,1.05,1.25},axes);
    require(body.volume_m3==control.volume_m3 && body.center_offset_m==control.center_offset_m,
        "Presentation reconstruction changed buoyancy clipping.");
    patched.step(toggle);legacy.step(toggle);
    require(near(fan({0,0}).midpoints_m[1],1.1) && fan({0,0}).midpoints_m[1]==fan({1,0}).midpoints_m[3] &&
        patched.save()==legacy.save(),"A toggled face did not reconstruct after commit or changed saved state.");
    Region restored(definition);
    restored.restore(patched.save(),1);
    require(restored.presentation_bed({0,0}).continuous->midpoints_m==fan({0,0}).midpoints_m,
        "Restoring committed gate state changed the reconstructed geometry.");

    definition.faces={{{0,0},FaceAxis::x,{1,1.1},"",1}};
    Region raised(definition);
    require(raised.presentation_bed({0,0}).continuous->midpoints_m[1]==1 &&
        raised.presentation_bed({1,0}).continuous->midpoints_m[3]==1.2,
        "A raised sill below only one donor merged their optical faces.");
    definition.faces.clear();
    definition.optics->continuous_surface->max_stage_step_m=.05;
    Region drop(definition);
    require(drop.presentation_bed({0,0}).continuous->midpoints_m[1]==1 &&
        drop.presentation_bed({1,0}).continuous->midpoints_m[3]==1.2,
        "The configured geometric step bound did not preserve a falling edge.");

    definition.optics->offshore=poima::WaterOffshore{poima::WaterEdge::max_x,1.6,20};
    Region joined(definition);
    const auto sea_fan=joined.presentation_bed({1,0}).continuous.value();
    require(sea_fan.corners_m[1]==1.6 && sea_fan.corners_m[2]==1.6 &&
        sea_fan.midpoints_m[1]==1.6 && sea_fan.center_m==1.2,
        "Continuous terrain water did not retain the exact offshore datum on its selected edge.");

    definition.optics->offshore.reset();
    definition.config.relaxation_per_second=6;
    definition.currents=WaterCurrents{1,.01};
    Region flowing(definition);
    definition.optics->continuous_surface.reset();
    Region unsmoothed(definition);
    for(int tick=0;tick<8;++tick) {
        flowing.step();unsmoothed.step();
        const auto smooth=flowing.grid().snapshot(),plain=unsmoothed.grid().snapshot();
        require(smooth.depths_m==plain.depths_m && smooth.last_transfers->x_m==plain.last_transfers->x_m &&
            smooth.last_transfers->z_m==plain.last_transfers->z_m && flowing.save()==unsmoothed.save(),
            "Presentation reconstruction changed accepted flow or the hydraulic save.");
    }
}

void continuous_water_preserves_sloped_banks_without_dry_shortcuts() {
    using namespace poima::water;
    const auto near=[](double a,double b){return std::abs(a-b)<2e-12;};
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=2,.relaxation_per_second=0},
        .floor_heights_m={1,0,0,0}, .initial_depths_m={0,.6,.7,.8},
        .faces={{{1,0},FaceAxis::z,{1,{}},"use.sluice",0}},
        .plan_sha256=std::string(64,'a'),
        .optics=poima::WaterOptics{.extinction_per_m={1,1,1},.scattered_radiance={0,0,0},
            .follow_terrain=true,.continuous_surface=poima::WaterContinuousSurface{.25}},
        .shore_corner_heights_m={1,0,0,0,0,0,0,0,0},
    };
    Region bank(definition);
    const auto connected=bank.presentation_bed({0,0});
    const auto east=bank.presentation_bed({1,0}).continuous.value();
    const auto south=bank.presentation_bed({0,1}).continuous.value();
    require(connected.continuous && connected.inactive_wedges==9u && connected.continuous->center_m==1 &&
        near(connected.continuous->corners_m[2],.7) &&
        connected.continuous->corners_m[2]==east.corners_m[3] &&
        connected.continuous->corners_m[2]==south.corners_m[1] &&
        connected.continuous->midpoints_m[1]==east.midpoints_m[3] &&
        connected.continuous->midpoints_m[2]==south.midpoints_m[0],
        "The mixed wet/dry T-junction lost its legitimate donor fringe or split its shared edges.");
    const auto fringe=bank.sample_world(.95,.6);
    const auto hit=bank.surface_entry({.95,2,.6},{.95,0,.6});
    require(fringe && hit && fringe->depth_m>0 && near(fringe->surface_height_m,hit->position_m[1]) &&
        bank.grid().sample({0,0}).depth_m==0 && fringe->volume_m3==0,
        "A sloped dry cell lost its clipped optical fringe or acquired conserved water.");
    bank.step(toggle);
    auto disconnected=bank.presentation_bed({0,0});
    require(disconnected.continuous && disconnected.continuous->corners_m[2]==0 &&
        bank.presentation_bed({1,0}).continuous->corners_m[3]==0 &&
        bank.presentation_bed({0,1}).continuous->corners_m[1]==0,
        "Independent wet pools at a dry corner retained a positive top connection.");
    require(bank.sample_world(.75,.75)->depth_m==0 &&
        !bank.surface_entry({.75,2,.75},{.75,0,.75}) && bank.sample_world(.95,.55)->depth_m>0,
        "Dry shortcut removal suppressed valid bank coverage or left a wet diagonal.");

    definition.shore_corner_heights_m={1,1,0,1,1,0,0,0,0};
    Region flat(definition);
    require(!flat.presentation_bed({0,0}).continuous && flat.sample_world(.95,.55)->depth_m==0,
        "The fitted fan inundated a flat dry bank above all donor stages.");
    definition.shore_corner_heights_m={1,0,0,0,0,0,0,0,0};
    definition.faces.push_back({{0,0},FaceAxis::x,{0,{}},"",1});
    definition.faces.push_back({{0,0},FaceAxis::z,{1,.75},"",1});
    Region blocked(definition);
    require(!blocked.presentation_bed({0,0}).continuous && !blocked.surface_entry({.95,2,.55},{.95,0,.55}),
        "A closed gate or raised sill granted a dry fringe.");

    for(double bound:{.001,3.}) {
        definition.optics->continuous_surface->max_stage_step_m=bound;
        require(poima::water::optics_json(*definition.optics).at("continuous_surface").at("max_stage_step_m")==bound,
            "The opt-in profile did not serialize its exact bound.");
        (void)Region(definition);
    }
    for(double invalid:{0.,.0009,3.001,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
        definition.optics->continuous_surface->max_stage_step_m=invalid;
        rejects<std::invalid_argument>([&]{(void)Region(definition);},"Invalid continuous stage bound was admitted.");
    }
    definition.optics->continuous_surface->max_stage_step_m=.1;
    definition.optics->follow_terrain=false;
    definition.shore_corner_heights_m.clear();
    rejects<std::invalid_argument>([&]{(void)Region(definition);},"Continuous surface without a fitted bed was admitted.");
}

void continuous_water_and_styled_foam_share_committed_state() {
    using namespace poima::water;
    auto definition=canal();
    definition.optics=poima::WaterOptics{.extinction_per_m={1,1,1},.scattered_radiance={0,0,0},.follow_terrain=true};
    definition.shore_corner_heights_m.assign(15,0);
    definition.foam_transport=FoamTransport{1,.05,1,.8};
    Region omitted(definition);
    definition.optics->continuous_surface=poima::WaterContinuousSurface{.5};
    definition.optics->foam_surface=poima::WaterFoamSurface{.7,.5};
    Region combined(definition);
    const auto encoded=optics_json(*combined.optics());
    require(encoded.at("continuous_surface")==Json{{"max_stage_step_m",.5}} &&
        encoded.at("foam_surface")==Json{{"scale_m",.7},{"density_scale",.5}} &&
        !optics_json(*omitted.optics()).contains("continuous_surface") &&
        !optics_json(*omitted.optics()).contains("foam_surface"),
        "Combined or omitted surface profiles serialized incorrectly.");
    for(int tick=0;tick<4;++tick) {
        combined.step(repeated_toggle);omitted.step(repeated_toggle);
        require(combined.save()==omitted.save() && combined.grid().foam()->amounts_m==omitted.grid().foam()->amounts_m,
            "The optical profiles changed conserved hydraulic or transported foam state.");
    }
    definition.foam_transport.reset();
    rejects<std::invalid_argument>([&]{(void)Region(definition);},"Foam styling without committed transport was admitted.");
    definition.foam_transport=FoamTransport{1,.05,1,.8};
    definition.optics->foam_surface->scale_m=.039;
    rejects<std::invalid_argument>([&]{(void)Region(definition);},"Out-of-bounds style combined with continuity was admitted.");
}

void displaced_box_volume_matches_analytic_solids() {
    const auto near=[](double measured,double expected) {return std::abs(measured-expected)<1e-12;};
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=2,.origin_x_m=19,.origin_z_m=-11,.relaxation_per_second=0},
        .floor_heights_m={-1,-1,-1,-1},.initial_depths_m={2,0,2,0},
        .plan_sha256=std::string(64,'b'),
    };
    const std::array rectangular{std::array{.3,0.,0.},std::array{0.,.5,0.},std::array{0.,0.,.25}};
    Region shore(definition);
    const auto partial=shore.displaced_by_box({20,1,-10},rectangular);
    require(near(partial.volume_m3,.075) && near(partial.center_offset_m[0],-.15) &&
        near(partial.center_offset_m[1],-.25) && near(partial.center_offset_m[2],0),
        "The dry cells moved or duplicated the quarter-box water volume.");
    require(shore.displaced_by_box({20,1.5,-10},rectangular).volume_m3==0 &&
        shore.displaced_by_box({20,-1.5,-10},rectangular).volume_m3==0,
        "A box tangent to the top or bed displaces water.");

    definition.initial_depths_m={2,2,2,2};
    Region pool(definition);
    const auto q=std::numbers::sqrt2/4;
    const std::array tipped{std::array{q,q,0.},std::array{-q,q,0.},std::array{0.,0.,.5}};
    const auto half=pool.displaced_by_box({20,1,-10},tipped);
    require(near(half.volume_m3,.5) && near(half.center_offset_m[0],0) &&
        near(half.center_offset_m[1],-2*q/3) && near(half.center_offset_m[2],0),
        "The rotated half-cube differs across the four cell seams.");

    definition.config.cells_x=definition.config.cells_z=1;
    definition.floor_heights_m={.5};
    definition.initial_depths_m={.3};
    definition.shore_corner_heights_m={0,1,0,1};
    definition.optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true};
    const std::array square{std::array{.5,0.,0.},std::array{0.,.5,0.},std::array{0.,0.,.5}};
    Region beach(definition);
    const auto wedge=beach.displaced_by_box({19.5,.5,-10.5},square);
    require(near(wedge.volume_m3,.32) && near(wedge.center_offset_m[0],.8/3-.5) &&
        near(wedge.center_offset_m[1],1.6/3-.5) && near(wedge.center_offset_m[2],0),
        "The fitted sloping beach differs from its triangular prism.");

    definition.floor_heights_m={-1};
    definition.initial_depths_m={1.5};
    definition.shore_corner_heights_m={-1,-1,-1,-1};
    definition.optics->offshore=poima::WaterOffshore{poima::WaterEdge::max_x,.5,10};
    Region coast(definition);
    const auto seam=coast.displaced_by_box({20,.5,-10.5},square);
    require(near(seam.volume_m3,.5) && near(seam.center_offset_m[0],0) &&
        near(seam.center_offset_m[1],-.25) && near(seam.center_offset_m[2],0),
        "The offshore band and local grid overlap or leave a gap.");
}

void currents_share_committed_gate_flow_and_restore() {
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=1,.origin_x_m=25,.origin_z_m=-12,.relaxation_per_second=6},
        .floor_heights_m={0,0},.initial_depths_m={2,1},
        .faces={{{0,0},FaceAxis::x,{0,.25},"use.sluice",.5}},
        .plan_sha256=std::string(64,'d'),.rain_cells={{0,0}},
        .currents=poima::water::WaterCurrents{10,.01},
    };
    const auto near=[](double a,double b){return std::abs(a-b)<1e-12;};
    Region region(definition);
    require(region.current_at({0,0},25.5,-11.5)==std::array<double,3>{},
        "Initial water has a current before any fluid moved.");
    region.step();
    require(region.grid().face_discharge_m3_s({0,0},FaceAxis::x)==0,
        "A closed gate reported discharge.");
    region.step(toggle,100000,0);
    const auto pin=region.save();
    const auto flow=.5*.1*(2.0001-1.);
    const auto discharge=flow*60;
    require(pin.at("version")==3 && near(pin.at("face_transfers").at("x_m")[0],flow) &&
        near(region.grid().face_discharge_m3_s({0,0},FaceAxis::x),discharge),
        "Last transfer did not account for the water and rain before flow.");
    const auto left=discharge/(2.0001-flow),right=discharge/(1+flow);
    const auto velocity=region.current_at({0,0},25.75,-11.5);
    require(near(velocity[0],.75*left) && velocity[1]==0 && velocity[2]==0,
        "Current reconstruction did not interpolate signed discharge.");
    const std::array axes{std::array{.25,0.,0.},std::array{0.,.25,0.},std::array{0.,0.,.25}};
    const auto box=region.displaced_by_box({26,.5,-11.5},axes);
    require(near(box.volume_m3,.125) && near(box.water_velocity_m_s[0],.875*(left+right)*.5),
        "The spanning box did not average the two distinct wet cell velocities.");
    Region cold(definition);
    cold.restore(pin,2,1);
    require(cold.save()==pin && cold.current_at({0,0},25.75,-11.5)==velocity,
        "Cold water restore lost its last transfer or gate state.");
    for (auto bad : {Json::array({.01}),Json::array({"0.05"}),Json::array()}) {
        auto forged=pin;
        forged["face_transfers"]["x_m"]=std::move(bad);
        rejects<std::invalid_argument>([&]{cold.restore(forged,2,1);},"A forged current was accepted.");
        require(cold.save()==pin,"A rejected current save changed the live state.");
    }
    cold.step(toggle);
    require(cold.grid().face_discharge_m3_s({0,0},FaceAxis::x)==0,
        "A closed gate retained its previous discharge.");
    cold.restore(pin,2,1);
    require(cold.save()==pin,"Reopening a checkpoint did not restore the matching transfers.");

    definition.currents->max_speed_m_s=.1;
    definition.rain_cells.clear();
    std::swap(definition.initial_depths_m[0],definition.initial_depths_m[1]);
    Region reverse(definition);
    reverse.step(toggle);
    require(reverse.grid().face_discharge_m3_s({0,0},FaceAxis::x)<0 &&
        near(reverse.current_at({0,0},25.5,-11.5)[0],-.05),
        "Negative flow or the velocity limit was lost.");
}

void wake_pulse_propagates_only_across_wet_connected_faces() {
    RegionDefinition definition{
        .config={.cells_x=3,.cells_z=2,.origin_x_m=30,.origin_z_m=-12,.relaxation_per_second=0},
        .floor_heights_m=std::vector<double>(6,-1),.initial_depths_m=std::vector<double>(6,2),
        .faces={{{1,0},FaceAxis::x,{0,{}},"use.sluice",.5},{{0,0},FaceAxis::z,{0,{}},{},0},
            {{1,0},FaceAxis::z,{0,{}},{},0},{{2,0},FaceAxis::z,{0,{}},{},0}},
        .plan_sha256=std::string(64,'e'),
        .optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true},
        .shore_corner_heights_m=std::vector<double>(12,-1),
        .currents=poima::water::WaterCurrents{5,.1},
        .surface_wakes=poima::water::SurfaceWakes{12,2,.1,.4},
    };
    const auto near=[](double measured,double expected){return std::abs(measured-expected)<1e-13;};
    Region live(definition);
    const std::array pulse{poima::water::WakeDriver{30.5,-11.5,3,0}};
    live.step({},0,{},pulse);
    const auto crest=live.sample_world(31.5,-11.5);
    const auto entry=live.surface_entry({31.5,1.5,-11.5},{31.5,.5,-11.5});
    const auto amplitude=.4*3/60;
    require(entry && near(crest->surface_height_m,1+amplitude) &&
        near(entry->position_m[1],crest->surface_height_m) &&
        near(live.wakes()->height({0,0}),-amplitude) &&
        live.wakes()->height({2,0})==0 && live.wakes()->corner(2,1)==0,
        "A wake pulse changed the wrong water surface or crossed the sealed gate.");
    const double decay=std::exp(-2./60);
    const auto expected=2*amplitude*decay*(1-.2*.2);
    live.step();
    require(near(live.wakes()->height({1,0}),expected) && live.wakes()->height({2,0})==0 &&
        live.grid().volume_m3()==12,"The damped wake recurrence or water volume differs.");
    const auto checkpoint=live.save();
    require(checkpoint.at("version")==4 && checkpoint.contains("face_transfers") && checkpoint.contains("wakes"),
        "Combined currents and wakes omitted their continuation state.");
    Region cold(definition);
    cold.restore(checkpoint,2);
    live.step(toggle);
    cold.step(toggle);
    require(live.save()==cold.save() && cold.wakes()->height({2,0})>0,
        "The opened gate did not transmit the same wake after restore.");
    for (int i=0;i<360;++i) live.step();
    require(std::abs(live.wakes()->height({1,0}))<1e-5 && live.grid().volume_m3()==12,
        "The wake did not settle or leaked conserved water.");
    auto forged=checkpoint;
    forged["wakes"]["height_m"][2]=1.;
    rejects<std::invalid_argument>([&]{cold.restore(forged,2);},"A save with excessive wake height was accepted.");
    definition.surface_wakes->speed_m_s=31;
    rejects<std::invalid_argument>([&]{(void)Region(definition);},"An unstable wake speed was accepted.");
}

void occupied_body_volume_moves_water_without_adding_it() {
    RegionDefinition def{
        .config={.cells_x=2,.cells_z=1,.origin_x_m=17,.origin_z_m=-2,.relaxation_per_second=12},
        .floor_heights_m={0,0},.initial_depths_m={.5,.5},
        .faces={{{0,0},FaceAxis::x,{0,{}},"use.sluice",1}},
        .plan_sha256=std::string(64,'f'),
        .currents=poima::water::WaterCurrents{10,.01},
        .body_displacement=poima::water::BodyDisplacement{.3},
    };
    const auto near=[](double measured,double expected){return std::abs(measured-expected)<1e-12;};
    Region live(def);
    const std::array axes{std::array{.25,0.,0.},std::array{0.,.25,0.},std::array{0.,0.,.25}};
    std::array<double,2> occupied{};
    const auto body=live.displaced_by_box({17.5,.35,-1.5},axes,occupied);
    require(near(body.volume_m3,.1) && near(occupied[0],.1) && occupied[1]==0,
        "The occupied cell does not match the clipped box's submerged volume.");
    live.step({},0,{}, {},occupied);
    const auto closed=live.grid().sample({0,0});
    require(near(closed.surface_height_m,.6) && closed.depth_m==.5 &&
        live.grid().face_discharge_m3_s({0,0},FaceAxis::x)==0,
        "A sealed gate leaked pressure-driven flow.");
    live.step(toggle,0,{}, {},occupied);
    const auto left=live.grid().sample({0,0}),right=live.grid().sample({1,0});
    const auto column=live.sample_world(17.5,-1.5);
    require(near(left.depth_m,.48) && near(right.depth_m,.52) && live.grid().volume_m3()==1 &&
        near(live.grid().face_discharge_m3_s({0,0},FaceAxis::x),1.2) &&
        near(column->surface_height_m,.58) && near(column->depth_m,.58),
        "Occupation produced the wrong pressure, discharge or geometric depth.");
    const auto pin=live.save();
    require(pin.at("version")==5 && pin.contains("occupied_depths_m") && pin.contains("face_transfers"),
        "The pressure and current were not saved together.");
    Region cold(def);
    cold.restore(pin,2);
    require(cold.save()==pin,"Reload changed the committed pressure.");
    auto forged=pin;
    forged["occupied_depths_m"][0]=.15;
    rejects<std::invalid_argument>([&]{cold.restore(forged,2);},"Forged pressure disagrees with the saved transfer.");
    require(cold.save()==pin,"A rejected pressure record changed the restored state.");
    cold.step();
    require(cold.grid().occupied_depth_m({0,0})==0 &&
        cold.grid().face_discharge_m3_s({0,0},FaceAxis::x)<0,
        "Removing the body failed to release its occupied water column.");

    def.config.cells_x=def.config.cells_z=3;
    def.floor_heights_m.assign(9,0);
    def.initial_depths_m.assign(9,0);
    def.initial_depths_m[4]=.05;
    def.faces.clear();
    Region shallow(def);
    std::array<double,9> saturated{};
    saturated[4]=100;
    shallow.step({},0,{}, {},saturated);
    require(near(shallow.grid().sample({1,1}).depth_m,.01) && near(shallow.grid().volume_m3(),.05) &&
        near(shallow.grid().sample({1,1}).surface_height_m,.0125) && shallow.grid().occupied_depth_m({1,1})==.3,
        "Multi-face outflow exceeded the donor or the shallow stage cap.");
}

void equal_counterflow_ports_withdraw_foam() {
    using namespace poima::water;
    RegionDefinition definition{
        .config={.cells_x=2,.cells_z=1,.relaxation_per_second=7.5},
        .floor_heights_m={0,.25},.initial_depths_m={.75,.125},
        .faces={{{0,0},FaceAxis::x,{.openness=1},"use.sluice",0}},
        .plan_sha256=std::string(64,'8'),
        .optics=poima::WaterOptics{.extinction_per_m={},.scattered_radiance={},.follow_terrain=true},
        .shore_corner_heights_m={0,.125,.25,0,.125,.25},
        .storage=StorageDefinition{
            {{"high",0,1,1,.546875},{"low",0,1,1,.296875}},
            {{"in",std::string("high"),Cell{1,0},0,15,2,0,"use.sluice",1},
             {"out",Cell{1,0},std::string("low"),0,15,2,0,"use.sluice",1}},
        },
        .foam_transport=FoamTransport{1,.05,1,1},
    };
    const auto near=[](double measured,double expected){return std::abs(measured-expected)<1e-12;};
    Region region(definition);
    region.step();
    constexpr double receiving_depth=.171875, flow_volume=.03125;
    const auto decay=std::exp2(-step_seconds);
    const auto before=region.grid().foam_amount_m({1,0});
    require(near(region.grid().sample({1,0}).depth_m,receiving_depth) && near(before,.046875*decay),
            "The first hydraulic step did not create the expected foam before port exchange.");
    const auto water=region.step(toggle);
    const auto storage=region.storage()->inspect();
    require(near(storage["ports"][0]["discharge_m3_s"],flow_volume/step_seconds) &&
            near(storage["ports"][1]["discharge_m3_s"],flow_volume/step_seconds) &&
            near(storage["reservoirs"][0]["volume_m3"],.546875-flow_volume) &&
            near(storage["reservoirs"][1]["volume_m3"],.296875+flow_volume),
            "Independent reservoir ports did not supply and withdraw equal positive accepted volumes.");
    require(near(region.grid().sample({1,0}).depth_m,receiving_depth) &&
            near(water.volume_before_m3,water.volume_after_m3) && water.supplied_m3==0 && water.drained_m3==0,
            "Equal counterflow changed liquid depth or the system volume ledger.");
    const auto withdrawal=before*flow_volume/receiving_depth;
    const auto retained=before-withdrawal;
    const auto& report=region.grid().foam()->report;
    require(near(report.before_m3,before) && near(report.drained_m3,withdrawal) &&
            near(report.decayed_m3,retained*(1-decay)) && near(report.after_m3,retained*decay) &&
            report.generated_m3==0 && report.discarded_m3==0 &&
            near(region.grid().foam_amount_m({1,0}),retained*decay),
            "Equal net water exchange concealed the gross withdrawal of foam.");
}

void finite_storage_ports_reverse_and_survive_restore() {
    using namespace poima::water;
    RegionDefinition def{
        .config={.cells_x=1,.cells_z=1,.relaxation_per_second=0},
        .floor_heights_m={0},.initial_depths_m={.2},.exchanges={{{0,0},12,0}},
        .plan_sha256=std::string(64,'8'),
        .storage=StorageDefinition{
            {{"cistern",0,1,2,.6}},
            {{"pipe",std::string("cistern"),Cell{0,0},0,12,20,1,"use.sluice",0}},
        },
    };
    const auto near=[](double measured,double expected){return std::abs(measured-expected)<1e-12;};
    Region live(def);
    require(live.save().at("version")==6, "Storage must select its own checkpoint version.");
    const auto first = live.step();
    const auto first_save = live.save();
    const auto first_storage = live.storage()->inspect();
    require(near(first_storage["ports"][0]["discharge_m3_s"],4.8) &&
            near(first_storage["reservoirs"][0]["volume_m3"],.52) &&
            near(live.grid().sample({0,0}).depth_m,.48) && near(first.volume_after_m3,1) && near(first.supplied_m3,.2),
        "A reservoir transfer must conserve water and remain separate from the external source.");
    auto forged = first_save;
    forged["storage"]["transfers_m3"][0]=.04;
    rejects<std::invalid_argument>([&]{live.restore(forged,1);},"An impossible first-tick reservoir receipt was accepted.");
    require(live.save()==first_save,"A rejected storage restore changed committed water.");
    Region replay(def);
    replay.restore(Json::parse(first_save.dump()),1);
    for (int i=0;i<2;++i) { live.step(); replay.step(); }
    require(live.save()==replay.save() && near(live.storage()->inspect()["ports"][0]["discharge_m3_s"],-2.112) &&
            near(live.storage()->volume_m3(),.5472) && near(live.last_report()->volume_after_m3,1.4),
        "A downstream source did not reverse the same port after restoration.");
    live.step(repeated_toggle);
    require(live.storage()->inspect()["ports"][0]["openness"]==0 &&
            live.storage()->inspect()["ports"][0]["discharge_m3_s"]==0,
        "Repeated input edges toggled the same storage gate twice.");

    def.config.cells_x = 2;
    def.floor_heights_m.push_back(0);
    def.initial_depths_m.push_back(max_water_depth_m);
    def.exchanges = {{{1,0},12,0}};
    def.storage->ports[0].openness = 0;
    def.storage->ports[0].action_openness = 1;
    Region blocked(def);
    const auto before = blocked.save();
    rejects<std::overflow_error>([&]{blocked.step(toggle);},"An overfull grid step was accepted.");
    require(blocked.save()==before,"A rejected grid step consumed reservoir water or changed its gate.");
}

void placed_reservoirs_share_physics_water_levels() {
    using namespace poima::water;
    RegionDefinition definition{
        .config={.cells_x=1,.cells_z=1}, .floor_heights_m={0}, .initial_depths_m={.25},
        .plan_sha256=std::string(64,'d'), .optics=poima::WaterOptics{{.8,.4,.15},{.03,.12,.22}},
        .storage=StorageDefinition{
            {{"cistern",0,1,2,.85,ReservoirFootprint{{2,2},{1,1}}}},
            {{"spill",std::string("cistern"),Cell{0,0},0,12,20,0,"use.sluice",1}},
        },
    };
    Region basin(definition);
    const auto near=[](double a,double b){ return std::abs(a-b)<1e-12; };
    const std::array axes{std::array{.2,0.,0.},std::array{0.,.1,0.},std::array{0.,0.,.2}};
    const auto see=[&](double top) {
        auto hit=basin.surface_entry({2.5,2.,2.5},{2.5,0.,2.5});
        require(hit && hit->reservoir=="cistern" && !hit->cell && near(hit->position_m[1],top),"Tank sweep missed its surface.");
        require(near(basin.submersion_at(2.5,.65,2.5),top-.65) && basin.submersion_at(3,.65,2.5)==0 &&
            basin.submersion_at(2.5,-.01,2.5)==0,"Tank submersion crossed an outside boundary.");
        const auto displacement=basin.displaced_by_box({2.5,.8,2.5},axes);
        require(near(displacement.volume_m3,.16*(top-.7)) && near(displacement.center_offset_m[1],(.7+top)/2-.8),
            "Tank clipping differs from the analytic submerged box.");
    };
    see(.85);
    basin.step(toggle);
    see(.73);
    require(near(basin.grid().sample({0,0}).depth_m,.37),"Spill did not reach the downstream water surface.");
    Region restored(definition);
    restored.restore(basin.save(),1);
    require(restored.save()==basin.save() && near(restored.submersion_at(2.5,.65,2.5),.08),"Restored tank waterline differs.");
    definition.optics->offshore=poima::WaterOffshore{poima::WaterEdge::max_x,0,1};
    rejects<std::invalid_argument>([&]{Region invalid(definition);},"A tank could intersect the offshore half-plane.");
}

void directed_reservoir_exchange_conserves_water() {
    using namespace poima::water;
    RegionDefinition definition{
        .config={.cells_x=1,.cells_z=1}, .floor_heights_m={0}, .initial_depths_m={0},
        .plan_sha256=std::string(64,'a'),
        .storage=StorageDefinition{
            {{"cistern",0,1,1,.012}, {"vessel",0,1,.004,0}, {"trough",0,1,.007,.004}},
            {{"closed",std::string("cistern"),Cell{0,0},0.,1.,1.,0.,{},1.}},
        },
    };
    Region yard(definition);
    const auto original=yard.save();
    rejects<std::invalid_argument>([&]{yard.exchange_reservoirs("missing","vessel",.003);},"Unknown donor accepted.");
    rejects<std::invalid_argument>([&]{yard.exchange_reservoirs("cistern","missing",.003);},"Unknown receiver accepted.");
    rejects<std::invalid_argument>([&]{yard.exchange_reservoirs("cistern","cistern",.003);},"Self exchange accepted.");
    rejects<std::invalid_argument>([&]{yard.exchange_reservoirs("cistern","vessel",std::numeric_limits<double>::infinity());},"Infinite request accepted.");
    require(yard.save()==original,"A rejected exchange altered saved state.");
    require(yard.exchange_reservoirs("cistern","vessel",.01)==.004,"Fill did not clamp to vessel capacity.");
    require(yard.exchange_reservoirs("cistern","vessel",.003)==0.,"Full vessel admitted water.");
    require(yard.exchange_reservoirs("vessel","trough",.004)==.003,"Pour did not clamp to available space.");
    require(std::abs(yard.storage()->contents("vessel").volume_m3-.001)<1e-15 &&
        yard.storage()->contents("trough").volume_m3==.007,"The excess pour did not stay in the vessel.");
    const auto report=yard.step();
    require(std::abs(report.volume_after_m3-.016)<1e-15 && report.supplied_m3==0. && report.drained_m3==0.,
        "Directed exchange changed the combined hydraulic ledger.");
    const auto directed=yard.save();
    Region cold(definition);
    cold.restore(directed,1);
    require(cold.save()==directed,"Directed contents differ after restoring the region.");
    auto forged=directed;
    forged["storage"]["exchanges"]["commands"][0]["requested_m3"]=.001;
    rejects<std::invalid_argument>([&]{cold.restore(forged,1);},"A changed exchange volume survived restore.");
    require(cold.save()==directed,"Invalid exchange changed the previous region.");
    forged=directed;
    auto& reordered=forged["storage"]["exchanges"]["commands"];
    std::swap(reordered[0],reordered[1]);
    rejects<std::invalid_argument>([&]{cold.restore(forged,1);},"Swapped first-tick exchange order survived restore.");
    forged=directed;
    // Keep the same total and valid capacities but falsify the authored start.
    forged["storage"]["exchanges"]["before_m3"]={.011,.005,0.};
    rejects<std::invalid_argument>([&]{cold.restore(forged,1);},"A wrong first-tick starting volume survived restore.");
    forged=directed;
    auto& excess=forged["storage"]["exchanges"]["commands"];
    const auto example=excess[0];
    while (excess.size()<=max_reservoir_exchanges)excess.push_back(example);
    rejects<std::invalid_argument>([&]{cold.restore(forged,1);},"An over-budget exchange receipt survived restore.");
    forged=directed;
    forged["storage"].erase("exchanges");
    rejects<std::invalid_argument>([&]{cold.restore(forged,1);},"Missing receipt bypassed first-tick balance.");
    require(cold.save()==directed,"Invalid first-tick saves altered existing storage.");
    yard.step();
    require(!yard.save()["storage"].contains("exchanges"),"Inactive tick retained an exchange receipt.");
    cold.restore(yard.save(),2);
    require(cold.save()==yard.save(),"Inactive tick failed restore after a directed exchange.");

    Region legacy(definition);
    require(legacy.exchange_reservoirs("vessel","cistern",.002)==0.,"Empty donor transferred water.");
    (void)legacy.storage()->contents("cistern");
    legacy.step();
    const auto no_exchange=legacy.save();
    require(!no_exchange["storage"].contains("exchanges"),"Legacy shape acquired an empty exchange receipt.");
    cold.restore(no_exchange,1);
    require(cold.save().dump()==no_exchange.dump(),"No-exchange first-tick save changed canonical bytes.");
}

void high_range_exchange_and_passive_flow_restore() {
    using namespace poima::water;
    const RegionDefinition definition{
        .config={.cells_x=1,.cells_z=1}, .floor_heights_m={0}, .initial_depths_m={0},
        .plan_sha256=std::string(64,'a'),
        .storage=StorageDefinition{
            {{"a",0,1,1e6,900000}, {"b",0,1,1e6,0}, {"c",0,1,1e6,0}},
            {{"open",std::string("a"),Cell{0,0},0.,1.,1.,1.,{},1.}},
        },
    };
    Region region(definition);
    require(region.exchange_reservoirs("a","b",500000.)==500000. &&
        region.exchange_reservoirs("a","c",.000001)==.000001 &&
        region.exchange_reservoirs("b","a",500000.)==500000.,
        "High-dynamic-range transfers were not admitted.");
    rejects<std::logic_error>([&]{(void)region.save();},"Pending exchanges produced an uncommitted save.");
    const auto report=region.step();
    require(std::abs(report.volume_after_m3-900000.)<1e-9 &&
        region.storage()->contents("c").volume_m3==.000001 &&
        region.storage()->transfer_m3("open")==step_seconds,"Passive flow differs after ordered exchanges.");
    Region cold(definition);
    cold.restore(region.save(),1);
    require(cold.save().dump()==region.save().dump(),"High-range receipt and open passive port failed first-tick restore.");
}

void overflow_weirs_obey_crest_and_tailwater() {
    using namespace poima::water;
    RegionDefinition definition{
        .config={.cells_x=1,.cells_z=1}, .floor_heights_m={0}, .initial_depths_m={.25},
        .plan_sha256=std::string(64,'e'),
        .storage=StorageDefinition{
            {{"cistern",0,1,2,.9}},
            {{"spill",std::string("cistern"),Cell{0,0},.7,0,20,1,{},1,OverflowWeir{1,1.7}}},
        },
    };
    const auto near=[](double a,double b){ return std::abs(a-b)<1e-12; };
    Region free(definition);
    free.step();
    const auto saved=free.save();
    const auto free_rate=1.7*std::pow(.2,1.5);
    require(near(saved["storage"]["transfers_m3"][0],free_rate*step_seconds) &&
        near(free.grid().sample({0,0}).depth_m,.25+free_rate*step_seconds) &&
        near(free.last_report()->volume_after_m3,1.15),"The free-flow weir broke the crest discharge or volume ledger.");
    Region restored(definition);
    restored.restore(saved,1);
    for(int i=0;i<90;++i) { free.step(); restored.step(); }
    require(free.save()==restored.save() && free.storage()->volume_m3()>=.7,"Weir continuation changed or drained below its lip.");
    auto forged=saved;
    forged["storage"]["transfers_m3"][0]=-free_rate*step_seconds;
    rejects<std::invalid_argument>([&]{restored.restore(forged,1);},"A reversed spill survived restore validation.");

    definition.initial_depths_m[0]=.8;
    Region submerged(definition);
    submerged.step();
    const auto reduced=1.7*(std::pow(.2,1.5)-std::pow(.1,1.5))*step_seconds;
    require(near(submerged.save()["storage"]["transfers_m3"][0],reduced),"Tailwater did not reduce the weir discharge.");
    definition.initial_depths_m[0]=.96;
    Region backed_up(definition);
    backed_up.step();
    require(backed_up.save()["storage"]["transfers_m3"][0]==0 && backed_up.grid().sample({0,0}).depth_m==.96,
        "A backed-up spillway reversed flow.");
    definition.initial_depths_m[0]=.1;
    definition.storage->reservoirs[0].initial_volume_m3=.695;
    Region below_lip(definition);
    below_lip.step();
    require(below_lip.save()["storage"]["transfers_m3"][0]==0,"Water spilled before crossing the crest.");
}

}

int main() {
    try {
        local_foam_bathymetry_preserves_cooked_water();
        flood_through_authored_actions();
        invalid_definitions_are_rejected();
        foam_transport_state_restores_atomically();
        surface_ripples_are_frozen_presentation_data();
        restore_and_step_are_atomic();
        swell_shares_cell_edges_and_restores_phase();
        offshore_joins_only_the_selected_edge();
        surface_segments_cross_cells_and_clip_to_the_wet_bed();
        continuous_water_fans_share_wet_edges_and_preserve_barriers();
        continuous_water_preserves_sloped_banks_without_dry_shortcuts();
        continuous_water_and_styled_foam_share_committed_state();
        displaced_box_volume_matches_analytic_solids();
        currents_share_committed_gate_flow_and_restore();
        wake_pulse_propagates_only_across_wet_connected_faces();
        occupied_body_volume_moves_water_without_adding_it();
        equal_counterflow_ports_withdraw_foam();
        finite_storage_ports_reverse_and_survive_restore();
        placed_reservoirs_share_physics_water_levels();
        directed_reservoir_exchange_conserves_water();
        high_range_exchange_and_passive_flow_restore();
        overflow_weirs_obey_crest_and_tailwater();
        std::cout << "Water region tests passed.\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
