// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/water_region_definition.hpp"
#include "poima/water_bed.hpp"
#include "poima/water_wakes.hpp"
#include "poima/water_storage.hpp"

#include <nlohmann/json.hpp>
#include <string_view>

namespace poima::water {

nlohmann::json surface_ripples_json(const SurfaceRipples& ripples);
nlohmann::json surface_wave_layers_json(std::span<const SurfaceRipples> layers);
nlohmann::json swell_variation_json(const WaterSwellVariation& profile);
nlohmann::json listener_audio_json(const ListenerAudio& profile);
nlohmann::json optics_json(const WaterOptics& profile);
nlohmann::json currents_json(const WaterCurrents& profile);
nlohmann::json surface_wakes_json(const SurfaceWakes& profile);
nlohmann::json body_displacement_json(const BodyDisplacement& profile);

struct SurfaceEntry {
    double fraction;
    std::array<double,3> position_m, normal;
    std::optional<Cell> cell; // The offshore plane has no cell.
    std::optional<std::string_view> reservoir{};
};

struct FoamDepthReference {
    double coarse_bed_height_m, visual_bed_height_m, depth_m, bathymetry_weight;
    bool depth_eligible, emerged_bed;
};

struct Displacement {
    double volume_m3=0;
    std::array<double,3> center_offset_m{};
    std::array<double,3> water_velocity_m_s{};
};

// Advances one frozen authored region at the runtime's fixed tick rate.
class Region {
public:
    explicit Region(const RegionDefinition& definition);

    const Grid& grid() const noexcept { return grid_; }
    std::span<const RegionFace> face_rules() const noexcept { return faces_; }
    const std::string& plan_sha256() const noexcept { return plan_sha256_; }
    const std::optional<StepReport>& last_report() const noexcept { return last_report_; }
    std::span<const Cell> rain_cells() const noexcept { return rain_cells_; }
    const std::optional<SurfaceRipples>& surface_ripples() const noexcept { return surface_ripples_; }
    std::span<const SurfaceRipples> surface_wave_layers() const noexcept { return surface_wave_layers_; }
    std::span<const SurfaceRipples> surface_swell() const noexcept { return surface_swell_; }
    const std::optional<WaterSwellVariation>& swell_variation() const noexcept { return swell_variation_; }
    const std::optional<ListenerAudio>& listener_audio() const noexcept { return listener_audio_; }
    const std::optional<WaterOptics>& optics() const noexcept { return optics_; }
    const std::optional<WaterCurrents>& currents() const noexcept { return currents_; }
    const std::optional<WakeField>& wakes() const noexcept { return wakes_; }
    const std::optional<BodyDisplacement>& body_displacement() const noexcept { return body_displacement_; }
    const std::optional<WaterStorage>& storage() const noexcept { return storage_; }
    double exchange_reservoirs(std::string_view source,std::string_view destination,double requested_m3);
    bool displaced_surface() const noexcept { return !surface_swell_.empty() || wakes_.has_value(); }
    FittedWaterBed fitted_bed(Cell cell) const;
    // Derived surface for rendering and point/entry queries. Forces continue
    // to use fitted_bed and committed hydraulic volumes.
    FittedWaterBed presentation_bed(Cell cell) const;
    std::optional<CellSample> sample_world(double x_m,double z_m,
        std::optional<std::array<double,3>>* surface_normal=nullptr) const;
    std::optional<std::array<double,2>> offshore_levels(double x_m,double z_m) const noexcept;
    std::optional<SurfaceEntry> surface_entry(const std::array<double,3>& from,
                                             const std::array<double,3>& to) const;
    // The half-axes include scale and rotation. The returned moment is
    // expressed relative to the box center in world axes.
    Displacement displaced_by_box(const std::array<double,3>& center,
                                  const std::array<std::array<double,3>,3>& half_axes,
                                  std::span<double> occupied_cell_volumes_m3 = {}) const;
    std::array<double,3> current_at(Cell cell,double x_m,double z_m) const;
    double submersion_at(double x_m,double y_m,double z_m) const;
    std::uint64_t cumulative_rain_nm() const noexcept { return cumulative_rain_nm_; }
    double cumulative_rain_m3() const noexcept;

    // An action toggles each assigned gate once, even if it appears more
    // than once within the pressed edges for this tick.
    StepReport step(std::span<const std::string_view> pressed = {},
                    std::uint32_t rain_depth_nm = 0,
                    std::optional<std::uint64_t> first_quantum = {},
                    std::span<const WakeDriver> wake_drivers = {},
                    std::span<const double> occupied_cell_volumes_m3 = {});
    nlohmann::json save() const;
    void restore(const nlohmann::json& saved, std::uint64_t expected_tick,
                 std::optional<std::uint64_t> next_quantum = {});

    const std::shared_ptr<const FoamBed>& foam_bed() const noexcept { return foam_bed_; }
    std::optional<FoamDepthReference> foam_depth_reference(const SurfaceEntry& entry) const;

private:
    Grid grid_;
    std::vector<double> initial_depths_m_;
    std::vector<RegionFace> faces_;
    std::vector<CellExchange> exchanges_;
    std::string plan_sha256_;
    std::optional<StepReport> last_report_;
    std::vector<Cell> rain_cells_;
    std::optional<SurfaceRipples> surface_ripples_;
    std::vector<SurfaceRipples> surface_wave_layers_;
    std::optional<ListenerAudio> listener_audio_;
    std::optional<WaterOptics> optics_;
    std::vector<double> shore_corner_heights_m_;
    struct SwellWave {
        std::array<double,2> frequency;
        std::array<double,2> direction;
        double amplitude_m;
        std::uint32_t period_ticks;
    };
    std::vector<SurfaceRipples> surface_swell_;
    std::optional<WaterSwellVariation> swell_variation_;
    std::optional<WaterCurrents> currents_;
    std::optional<WakeField> wakes_;
    std::optional<BodyDisplacement> body_displacement_;
    std::optional<WaterStorage> storage_;
    std::optional<SurfaceEntry> terrain_surface_entry(const std::array<double,3>& from,
                                                     const std::array<double,3>& to) const;
    std::uint32_t snapshot_version() const noexcept;
    std::vector<SwellWave> swell_waves_;
    double swell_amplitude_m_=0;
    double swell_at(double cell_x,double cell_z) const noexcept;
    std::uint64_t cumulative_rain_nm_ = 0;
    std::uint32_t last_rain_nm_ = 0;
    std::optional<std::uint64_t> first_rain_quantum_;
    double rain_volume_m3(std::uint64_t depth_nm) const noexcept;
    std::shared_ptr<const FoamBed> foam_bed_;
};

}
