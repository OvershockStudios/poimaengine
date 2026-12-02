// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/water_foam_transport.hpp"

#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <vector>

namespace poima::water {

inline constexpr std::uint32_t max_grid_side = 256;
inline constexpr double max_water_depth_m = 1'000'000;
inline constexpr double step_seconds = 1.0 / 60.0;

struct Cell {
    std::uint32_t x = 0;
    std::uint32_t z = 0;
};

struct GridConfig {
    std::uint32_t cells_x = 0;
    std::uint32_t cells_z = 0;
    double cell_size_m = 1;
    double origin_x_m = 0;
    double origin_z_m = 0;
    double relaxation_per_second = 6;
};

// Each interior face has one owner at the lower X or Z coordinate.
enum class FaceAxis { x, z };

struct FaceControl {
    double openness = 1;
    std::optional<double> sill_height_m;
};

struct CellExchange {
    Cell cell;
    double source_m3_per_second = 0;
    double drain_m3_per_second = 0;
};

struct CellVolumeChange {
    Cell cell;
    double volume_m3;
    // Gross withdrawal from the pre-storage liquid. A missing value denotes
    // the one-way transfer implied by the signed net volume.
    std::optional<double> withdrawn_m3{};
};

inline double body_stage_rise(double depth_m, double occupation_m) noexcept {
    // Preserve the stability margin of the four-face explicit pressure step.
    const auto limit = .25 * depth_m;
    return occupation_m < limit ? occupation_m : limit;
}

struct CellSample {
    Cell cell;
    double floor_height_m;
    double depth_m;
    double surface_height_m;
    double volume_m3;

    // The surface itself is air. Points beneath the terrain bed are outside the water.
    double submersion_at(double y_m) const noexcept {
        return y_m >= floor_height_m && y_m < surface_height_m ? surface_height_m - y_m : 0;
    }
};

struct StepReport {
    std::uint64_t tick;
    double volume_before_m3;
    double supplied_m3;
    double drained_m3;
    double volume_after_m3;
    double rain_m3 = 0;
};

struct FaceTransfers {
    // Signed depth-equivalent transfers, positive toward increasing X or Z.
    std::vector<double> x_m, z_m;
};

struct FoamReport {
    double before_m3=0, generated_m3=0, drained_m3=0, decayed_m3=0, discarded_m3=0, after_m3=0;
};

struct FoamState {
    FoamTransport transport;
    // Water depth times the dimensionless foam concentration, in metres.
    std::vector<double> amounts_m;
    FoamReport report;
};

struct Snapshot {
    GridConfig config;
    std::uint64_t tick = 0;
    std::vector<double> floor_heights_m;
    std::vector<double> depths_m;
    std::vector<FaceControl> x_faces;
    std::vector<FaceControl> z_faces;
    std::optional<FaceTransfers> last_transfers{};
    std::vector<double> occupied_depths_m{};
    std::optional<FoamState> foam{};
};

// One owner advances this localized, closed grid. Cells are row-major in X
// then Z. Exterior water transfer is explicit through the step's exchanges.
class Grid {
public:
    Grid(const GridConfig& config, std::span<const double> floor_heights_m,
         std::span<const double> initial_depths_m = {}, bool track_transfers = false,
         std::optional<FoamTransport> foam_transport = {});

    const GridConfig& config() const noexcept { return config_; }
    std::uint64_t tick() const noexcept { return tick_; }
    double volume_m3() const noexcept;
    CellSample sample(Cell cell) const;
    // Finds the cell containing a world-space point in the half-open X/Z footprint.
    std::optional<CellSample> sample_world(double x_m, double z_m) const;

    FaceControl face(Cell lower_cell, FaceAxis axis) const;
    void set_face(Cell lower_cell, FaceAxis axis, FaceControl control);
    double face_discharge_m3_s(Cell lower_cell, FaceAxis axis) const;
    double occupied_depth_m(Cell cell) const;
    const std::optional<FoamState>& foam() const noexcept { return foam_; }
    double foam_amount_m(Cell cell) const;

    // Apply storage transfers first, then rain and external exchanges, then
    // interior face flow. Both cell lists are unique and in row-major order.
    // Rejected steps leave the whole observable state intact.
    StepReport step(std::span<const CellExchange> exchanges = {},
                    std::span<const Cell> rain_cells = {}, double rain_depth_m = 0,
                    std::span<const double> occupied_depths_m = {},
                    std::span<const CellVolumeChange> storage_transfers = {});

    Snapshot snapshot() const;
    static Grid restore(const Snapshot& snapshot);
    // A region restores transfers after applying the gate states from the same tick.
    void restore_transfers(FaceTransfers transfers);

private:
    std::size_t cell_index(Cell cell) const;
    std::size_t face_index(Cell lower_cell, FaceAxis axis) const;

    GridConfig config_;
    double cell_area_m2_;
    std::uint64_t tick_ = 0;
    std::vector<double> floor_heights_;
    std::vector<double> depths_;
    std::vector<double> occupied_depths_, staged_occupied_depths_;
    std::vector<FaceControl> x_faces_;
    std::vector<FaceControl> z_faces_;
    std::optional<FaceTransfers> last_transfers_, staged_transfers_;
    std::vector<double> staged_depths_;
    std::vector<double> transfer_deltas_;
    std::vector<std::size_t> exchange_indices_;
    std::optional<FoamState> foam_;
    std::vector<double> staged_foam_, foam_deltas_, foam_sources_;
    double foam_decay_ = 1;
};

}
