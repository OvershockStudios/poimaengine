// SPDX-License-Identifier: Apache-2.0
#include "poima/shallow_water.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>

namespace {

using namespace poima::water;

constexpr FoamTransport transport_only{.max_depth_m = 1, .min_froude = 4, .half_life_s = 1, .source_strength = .5};
constexpr FoamTransport active{.max_depth_m = 1, .min_froude = .8, .half_life_s = 1, .source_strength = .5};

void require(bool condition, const char* failure) {
    if (!condition) throw std::runtime_error(failure);
}

void near(double actual, double expected, const char* failure) {
    if (!(std::abs(actual - expected) <= 2e-13)) {
        std::cerr << "Observed " << actual << ", expected " << expected << '\n';
        throw std::runtime_error(failure);
    }
}

double one_tick_decay() {
    return std::pow(2., -1. / 60);
}

Grid seeded(GridConfig config, std::span<const double> floors, std::span<const double> depths,
            std::span<const double> amounts, bool track_transfers = true, FoamTransport profile = transport_only) {
    auto saved = Grid(config, floors, depths, track_transfers, profile).snapshot();
    saved.tick = 1;
    saved.foam->amounts_m.assign(amounts.begin(), amounts.end());
    const auto volume = std::accumulate(amounts.begin(), amounts.end(), 0.) * config.cell_size_m * config.cell_size_m;
    saved.foam->report.before_m3 = saved.foam->report.after_m3 = volume;
    return Grid::restore(saved);
}

void check_ledger(const FoamReport& report, double before, double generated, double drained,
                  double decayed, double discarded, double after) {
    near(report.before_m3, before, "Incorrect pre-step foam amount.");
    near(report.generated_m3, generated, "Incorrect foam source volume.");
    near(report.drained_m3, drained, "Incorrect foam sink volume.");
    near(report.decayed_m3, decayed, "Incorrect foam decay volume.");
    near(report.discarded_m3, discarded, "Incorrect foam discard volume.");
    near(report.after_m3, after, "Incorrect post-step foam amount.");
    near(report.before_m3 + report.generated_m3 - report.drained_m3 - report.decayed_m3 -
         report.discarded_m3, report.after_m3, "Foam volume ledger is not balanced.");
}

void two_cell_flux_and_decay() {
    const std::array<double, 2> floors{};
    const GridConfig config{.cells_x = 2, .cells_z = 1, .cell_size_m = 2};
    const auto decay = one_tick_decay();
    auto run = [&](std::array<double, 2> depths, std::array<double, 2> amounts, Cell donor, Cell receiver,
                   double direction) {
        auto grid = seeded(config, floors, depths, amounts);
        grid.step();
        near(grid.face_discharge_m3_s({0, 0}, FaceAxis::x), direction * .06 * 4 * 60,
             "Accepted face discharge has wrong sign or magnitude.");
        near(grid.sample(donor).depth_m, .74, "Donor water depth is incorrect.");
        near(grid.sample(receiver).depth_m, .26, "Receiver water depth is incorrect.");
        near(grid.foam_amount_m(donor), .37 * decay, "Donor foam transport or decay is incorrect.");
        near(grid.foam_amount_m(receiver), .03 * decay, "Receiver foam transport or decay is incorrect.");
        check_ledger(grid.foam()->report, 1.6, 0, 0, 1.6 * (1 - decay), 0, 1.6 * decay);
        grid.set_face({0, 0}, FaceAxis::x, {.openness = 0});
        for (int tick = 1; tick < 60; ++tick) grid.step();
        near(grid.foam()->report.after_m3, .8, "Exactly one authored half-life did not halve foam.");
        near(grid.foam_amount_m(receiver), .015, "Foam moved through a closed gate during decay.");
    };
    run({.8, .2}, {.4, 0}, {0, 0}, {1, 0}, 1);
    run({.2, .8}, {0, .4}, {1, 0}, {0, 0}, -1);
}

void tracer_moves_one_face_per_tick() {
    const std::array<double, 3> floor{}, depth{.9, .6, .2}, amount{.45, 0, 0};
    auto grid = seeded({.cells_x = 3, .cells_z = 1}, floor, depth, amount, false);
    require(!grid.snapshot().last_transfers, "Passive foam enabled public face-transfer tracking.");
    const auto decay = one_tick_decay();
    grid.step();
    const auto receiver = grid.sample({1, 0});
    near(receiver.depth_m, .59, "Middle cell did not both receive and give liquid on the first tick.");
    near(grid.sample({2, 0}).depth_m, .24, "Second face did not carry water on the first tick.");
    near(grid.foam_amount_m({0, 0}), .435 * decay, "Incorrect first-face foam debit.");
    near(grid.foam_amount_m({1, 0}), .015 * decay, "Incorrect first-face foam credit.");
    require(grid.foam_amount_m({2, 0}) == 0, "Newly received foam crossed a second face in one tick.");
    grid.step();
    near(grid.foam_amount_m({2, 0}), (.035 * .015 / .59) * decay * decay,
         "Second face did not carry the previous tick's middle-cell foam.");
}

void dry_edge_requires_water_passage() {
    const std::array<double, 2> depth{.8, 0}, amount{.4, 0}, floors{}, high_shelf{0, 1};
    const GridConfig config{.cells_x = 2, .cells_z = 1};
    auto grid = seeded(config, floors, depth, amount);
    grid.set_face({0, 0}, FaceAxis::x, {.openness = 0});
    grid.step();
    require(grid.foam_amount_m({1, 0}) == 0 && grid.sample({1, 0}).depth_m == 0,
            "Foam or water crossed a closed gate into a dry cell.");
    grid.set_face({0, 0}, FaceAxis::x, {});
    grid.step();
    near(grid.sample({1, 0}).depth_m, .08, "Opening the gate did not wet the receiver.");
    near(grid.foam_amount_m({1, 0}), .04 * one_tick_decay() * one_tick_decay(),
         "Foam did not accompany water into the newly wet receiver.");

    auto shelf = seeded(config, high_shelf, depth, amount);
    shelf.step();
    require(shelf.foam_amount_m({1, 0}) == 0 && shelf.sample({1, 0}).depth_m == 0,
            "Foam or water crossed a dry bed shelf above the donor stage.");
}

void split_donor_budget() {
    const std::array<double, 9> floors{};
    const std::array<double, 9> depth{0, 0, 0, 0, 1, 0, 0, 0, 0};
    auto grid = seeded({.cells_x = 3, .cells_z = 3, .relaxation_per_second = 12}, floors, depth, depth);
    const std::array drain{CellExchange{.cell = {1, 1}, .drain_m3_per_second = 15}};
    grid.step(drain);
    for (const Cell neighbor : {Cell{1, 0}, Cell{0, 1}, Cell{2, 1}, Cell{1, 2}}) {
        near(grid.sample(neighbor).depth_m, .15, "One of four faces did not receive its water share.");
        near(grid.foam_amount_m(neighbor), .15 * one_tick_decay(), "Incorrect foam share for a split donor.");
    }
    near(grid.foam_amount_m({1, 1}), .15 * one_tick_decay(), "Combined outgoing foam exceeded the donor budget.");
    require(grid.foam_amount_m({0, 0}) == 0 && grid.foam_amount_m({2, 2}) == 0,
            "Split outgoing foam skipped to a diagonal neighbor.");
    check_ledger(grid.foam()->report, 1, 0, .25, .75 * (1 - one_tick_decay()), 0, .75 * one_tick_decay());
}

void generation_uses_uphill_flow_froude_and_final_depth() {
    const std::array<double, 2> floors{0, .3}, depth{.8, .1};
    const GridConfig config{.cells_x = 2, .cells_z = 1};
    auto run = [&](std::array<double, 2> beds, std::array<double, 2> water, FoamTransport profile,
                   Cell receiver, double incoming, double generated, double cell_size = 1) {
        auto scaled_config = config;
        scaled_config.cell_size_m = cell_size;
        Grid grid(scaled_config, beds, water, true, profile);
        grid.step();
        require(grid.face_discharge_m3_s({0, 0}, FaceAxis::x) != 0, "Fixture failed to drive accepted water flow.");
        near(grid.sample(receiver).depth_m, incoming, "Source gate changed hydraulic flow.");
        near(grid.foam_amount_m(receiver), generated * one_tick_decay(), "Source gate generated the wrong receiver amount.");
        const auto volume = generated * cell_size * cell_size;
        check_ledger(grid.foam()->report, 0, volume, 0, volume * (1 - one_tick_decay()),
                     0, volume * one_tick_decay());
    };
    // Donor head .5 minus receiver head .1, times relaxation 6/60.
    // Cross-section uses .8 m of donor water and a 1 m face width.
    const auto froude = (2.4 / .8) / std::sqrt(9.80665 * .8);
    const auto generated = .04 * .5 * (froude / .8 - 1);
    run(floors, depth, active, {1, 0}, .14, generated);
    // The 2 m cell doubles the speed proxy; the source ramp now saturates.
    run(floors, depth, active, {1, 0}, .14, .02, 2);
    run({.3, 0}, {.1, .8}, active, {0, 0}, .14, generated);
    auto profile = active;
    profile.min_froude = 2;
    run(floors, depth, profile, {1, 0}, .14, 0);
    profile = active;
    profile.max_depth_m = .13;
    run(floors, depth, profile, {1, 0}, .14, 0);
    run({0, 0}, depth, active, {1, 0}, .17, 0);
    run({.3, 0}, depth, active, {1, 0}, .18, 0);

    const std::array<double, 2> amounts{.8, .09};
    profile = active;
    profile.min_froude = .05;
    auto capped = seeded(config, floors, depth, amounts, true, profile);
    capped.step();
    // The Froude gate saturates and requests .02, but .13 of the final
    // .14 m receiver depth already carries foam after moving .04.
    near(capped.foam_amount_m({1, 0}), .14 * one_tick_decay(),
         "Generated foam exceeded the receiving cell's clean headroom.");
    check_ledger(capped.foam()->report, .89, .01, 0, .9 * (1 - one_tick_decay()), 0, .9 * one_tick_decay());
}

void external_exchange_ledger() {
    const std::array<double, 1> floor{}, depth{.8}, amount{.4};
    auto grid = seeded({.cells_x = 1, .cells_z = 1, .cell_size_m = 2}, floor, depth, amount);
    const std::array exchanges{CellExchange{.cell = {0, 0}, .source_m3_per_second = 6, .drain_m3_per_second = 18}};
    const std::array rain{Cell{0, 0}};
    const std::array storage{CellVolumeChange{.cell = {0, 0}, .volume_m3 = -.8}};
    const auto water = grid.step(exchanges, rain, .25, {}, storage);
    near(water.supplied_m3, .1, "Missing pass-through clean supply volume.");
    near(water.drained_m3, .3, "Incorrect actual external drain volume.");
    near(water.rain_m3, 1, "Incorrect clean rain input volume.");
    near(water.volume_after_m3, 3.2, "Incorrect post-exchange liquid volume.");
    // Remove .4 m³ of foam-equivalent storage first. After clean rain,
    // 1.2 m³ foam-equivalent is mixed in 3.4 m³ water. The .1 m³ clean
    // pass-through supply never dilutes the liquid in the cell.
    const double removed = .4 + .2 * 1.2 / 3.4;
    const double remaining = 1.6 - removed;
    check_ledger(grid.foam()->report, 1.6, 0, removed, remaining * (1 - one_tick_decay()), 0,
                 remaining * one_tick_decay());
    const std::array full_drain{CellExchange{.cell = {0, 0}, .drain_m3_per_second = 240}};
    grid.step(full_drain);
    require(grid.sample({0, 0}).depth_m == 0 && grid.foam_amount_m({0, 0}) == 0,
            "A completely drained cell retained foam.");
    check_ledger(grid.foam()->report, remaining * one_tick_decay(), 0, remaining * one_tick_decay(), 0, 0, 0);

    const std::array<double, 1> thin_depth{2e-6}, thin_amount{1e-6};
    auto thin = seeded({.cells_x = 1, .cells_z = 1}, floor, thin_depth, thin_amount);
    const std::array thin_drain{CellExchange{.cell = {0, 0}, .drain_m3_per_second = 90e-6}};
    thin.step(thin_drain);
    near(thin.sample({0, 0}).depth_m, .5e-6, "Optical dry cutoff implicitly removed a water film.");
    require(thin.foam_amount_m({0, 0}) == 0, "Nonparticipating water film retained foam.");
    check_ledger(thin.foam()->report, 1e-6, 0, .75e-6, 0, .25e-6, 0);
}

void invalid_gross_storage_is_atomic() {
    const std::array<double, 1> floor{}, depth{.8}, amount{.4};
    auto grid = seeded({.cells_x = 1, .cells_z = 1}, floor, depth, amount);
    const auto original = grid.snapshot();
    const std::array cases{
        CellVolumeChange{{0, 0}, 0, -.01},
        CellVolumeChange{{0, 0}, 0, std::numeric_limits<double>::infinity()},
        CellVolumeChange{{0, 0}, 0, std::numeric_limits<double>::quiet_NaN()},
        CellVolumeChange{{0, 0}, 0, .9},
        CellVolumeChange{{0, 0}, -.2, .1},
        CellVolumeChange{{0, 0}, max_water_depth_m - .8, .1},
    };
    for (const auto& change : cases) {
        bool rejected = false;
        try {
            grid.step({}, {}, 0, {}, std::span(&change, 1));
        } catch (const std::invalid_argument&) {
            rejected = true;
        }
        require(rejected, "Malformed gross storage transfer was accepted.");
        const auto after = grid.snapshot();
        require(after.tick == original.tick && after.depths_m == original.depths_m &&
                after.foam->amounts_m == original.foam->amounts_m,
                "Rejected gross storage transfer changed committed water or foam.");
        check_ledger(after.foam->report, .4, 0, 0, 0, 0, .4);
    }
}

void rest_and_observer_schedule() {
    const GridConfig config{.cells_x = 2, .cells_z = 1};
    const std::array<double, 2> floors{0, .25}, still{.75, .5}, incident{.75, 0};
    Grid rest(config, floors, still, true, active);
    for (int tick = 0; tick < 60; ++tick) rest.step();
    require(rest.face_discharge_m3_s({0, 0}, FaceAxis::x) == 0, "Lake at rest had accepted flow.");
    check_ledger(rest.foam()->report, 0, 0, 0, 0, 0, 0);
    auto disabled = active;
    disabled.source_strength = 0;
    Grid omitted(config, floors, incident, true);
    Grid zero_strength(config, floors, incident, true, disabled);
    omitted.step();
    zero_strength.step();
    require(!zero_strength.foam() && !zero_strength.snapshot().foam &&
            zero_strength.snapshot().depths_m == omitted.snapshot().depths_m &&
            zero_strength.snapshot().last_transfers->x_m == omitted.snapshot().last_transfers->x_m,
            "Zero source strength changed the existing disabled state.");
    Grid watched(config, floors, incident, true, active);
    Grid unobserved(config, floors, incident, true, active);
    for (int tick = 0; tick < 12; ++tick) {
        watched.step();
        require(watched.sample_world(1.5, .5).has_value(), "Observation missed the receiving cell.");
        require(watched.foam_amount_m({1, 0}) > 0, "Observer fixture did not generate foam.");
        unobserved.step();
    }
    const auto a = watched.snapshot();
    const auto b = unobserved.snapshot();
    require(a.depths_m == b.depths_m && a.foam->amounts_m == b.foam->amounts_m &&
            a.last_transfers->x_m == b.last_transfers->x_m, "Sampling schedule changed the solver trajectory.");
    const auto ra = a.foam->report;
    const auto rb = b.foam->report;
    require(ra.before_m3 == rb.before_m3 && ra.generated_m3 == rb.generated_m3 &&
            ra.drained_m3 == rb.drained_m3 && ra.decayed_m3 == rb.decayed_m3 &&
            ra.discarded_m3 == rb.discarded_m3 && ra.after_m3 == rb.after_m3,
            "Sampling schedule changed the recorded foam ledger.");
}

} // namespace

int main() {
    try {
        two_cell_flux_and_decay();
        tracer_moves_one_face_per_tick();
        dry_edge_requires_water_passage();
        split_donor_budget();
        generation_uses_uphill_flow_froude_and_final_depth();
        external_exchange_ledger();
        invalid_gross_storage_is_atomic();
        rest_and_observer_schedule();
    } catch (const std::exception& failure) {
        std::cerr << failure.what() << '\n';
        return 1;
    }
    std::cout << "Foam transport analytic flux, source, decay, wetting, donor budgets, sinks, and observation checks passed.\n";
}
