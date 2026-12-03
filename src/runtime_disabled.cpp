// SPDX-License-Identifier: Apache-2.0
#include "poima/runtime.hpp"
#include <stdexcept>
namespace poima {
struct Runtime::Impl {};
struct Runtime::PreparedMaterialUpdate::Data {};
Runtime::PreparedMaterialUpdate::PreparedMaterialUpdate() noexcept=default;
Runtime::PreparedMaterialUpdate::PreparedMaterialUpdate(std::unique_ptr<Data> data) noexcept:data_(std::move(data)) {}
Runtime::PreparedMaterialUpdate::~PreparedMaterialUpdate()=default;
Runtime::PreparedMaterialUpdate::PreparedMaterialUpdate(PreparedMaterialUpdate&&) noexcept=default;
Runtime::PreparedMaterialUpdate& Runtime::PreparedMaterialUpdate::operator=(PreparedMaterialUpdate&&) noexcept=default;
Runtime::PreparedMaterialUpdate Runtime::prepare_materials(std::uint64_t,std::uint64_t,const std::vector<RuntimeMaterialEdit>&) const { throw std::runtime_error("Simulation is not built."); }
bool Runtime::commit_materials(PreparedMaterialUpdate&&) noexcept { return false; }
struct Runtime::PreparedTextureUpdate::Data {};
Runtime::PreparedTextureUpdate::PreparedTextureUpdate() noexcept=default;
Runtime::PreparedTextureUpdate::PreparedTextureUpdate(std::unique_ptr<Data> data) noexcept:data_(std::move(data)) {}
Runtime::PreparedTextureUpdate::~PreparedTextureUpdate()=default;
Runtime::PreparedTextureUpdate::PreparedTextureUpdate(PreparedTextureUpdate&&) noexcept=default;
Runtime::PreparedTextureUpdate& Runtime::PreparedTextureUpdate::operator=(PreparedTextureUpdate&&) noexcept=default;
Runtime::PreparedTextureUpdate Runtime::prepare_textures(std::uint64_t,std::uint64_t,const std::vector<RuntimeTextureEdit>&) const { throw std::runtime_error("Simulation is not built."); }
bool Runtime::commit_textures(PreparedTextureUpdate&&) noexcept { return false; }
std::uint64_t Runtime::material_revision() const { throw std::runtime_error("Simulation is not built."); }
bool Runtime::available() { return false; }
Runtime::Runtime(const RuntimeDefinition&,std::shared_ptr<jobs::Executor>) { throw std::runtime_error("Simulation is not built. Configure POIMA_ENABLE_SIMULATION=ON."); }
Runtime::~Runtime()=default;
const std::string& Runtime::presentation_source_id() const { throw std::runtime_error("Simulation is not built."); }
const std::vector<RuntimeSpawnTemplate>& Runtime::spawn_templates() const { throw std::runtime_error("Simulation is not built."); }
RuntimeStructureResult Runtime::change_structure(std::uint64_t,const std::vector<RuntimeSpawnRequest>&,const std::vector<std::string>&) { throw std::runtime_error("Simulation is not built."); }
std::uint64_t Runtime::structure_revision() const { throw std::runtime_error("Simulation is not built."); }
std::map<std::string,RuntimeAttachmentBinding> Runtime::attachments() const { throw std::runtime_error("Simulation is not built."); }
std::map<std::string,RuntimeAttachmentOutcome> Runtime::attachment_outcomes() const { throw std::runtime_error("Simulation is not built."); }
void Runtime::change_attachments(std::uint64_t,const std::vector<RuntimeAttachmentCommand>&) { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::release_attachment(std::uint64_t,const RuntimeAttachmentRelease&) { throw std::runtime_error("Simulation is not built."); }
RuntimeSpawnInstance Runtime::instance(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::instance_node(const std::string&,const std::string&) const { throw std::runtime_error("Simulation is not built."); }
bool Runtime::is_player_controller(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::vector<std::pair<std::string,std::string>> Runtime::player_controllers() const { throw std::runtime_error("Simulation is not built."); }
std::vector<std::string> Runtime::camera_ids() const { throw std::runtime_error("Simulation is not built."); }
const RuntimeDefinition& Runtime::live_definition() const { throw std::runtime_error("Simulation is not built."); }
RuntimeSummary Runtime::inspect() const { throw std::runtime_error("Simulation is not built."); }
RuntimeEntityState Runtime::entity(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeJointPose> Runtime::joint_pose(const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::save_snapshot(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
void Runtime::validate_snapshot(const RuntimeDefinition&,const std::string&,const std::string&,std::shared_ptr<jobs::Executor>) { throw std::runtime_error("Simulation is not built."); }
std::unique_ptr<Runtime> Runtime::from_snapshot(const RuntimeDefinition&,const std::string&,const std::string&,const std::optional<GameplayConfig>&,std::shared_ptr<jobs::Executor>) { throw std::runtime_error("Simulation is not built."); }
std::unique_ptr<Runtime> Runtime::from_snapshot_with_gameplay(const RuntimeDefinition&,const std::string&,const std::string&,std::unique_ptr<Gameplay>,std::shared_ptr<jobs::Executor>) { throw std::runtime_error("Simulation is not built."); }
std::vector<RuntimeStructureResult> Runtime::step(std::uint32_t, const std::vector<RuntimeInput>&, const std::vector<KinematicTarget>&,const std::vector<SoundCommand>&,const std::vector<AnimationCommand>&,const std::vector<RuntimeStructureTick>&,const std::vector<RuntimeIkCommand>&,const std::vector<RuntimeRootMotionCommand>&,const std::vector<RuntimeCameraLensCommand>&,const std::vector<RuntimeCharacterStanceCommand>&,const std::vector<RuntimeGroundingCommand>&,const std::vector<AnimationRateCommand>&,const std::vector<RuntimeCameraPoseCommand>&,const std::vector<PhysicalRigCommand>&,std::span<const RuntimeSurfaceMarkCommand>,const std::optional<RuntimeSnowStamp>&,const std::optional<wetness::Dose>&,const std::optional<HorizontalWind>&) { throw std::runtime_error("Simulation is not built."); }
std::span<const RuntimeSurfaceMark> Runtime::surface_marks() const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeSurfaceMarkLifecycle> Runtime::surface_mark_lifecycle() const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeAnimationState> Runtime::animation(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<PhysicalRigObservation> Runtime::physical_rig(const std::string&,bool,bool) const { throw std::runtime_error("Simulation support is not built."); }
std::optional<ControllerHandoffObservation> Runtime::controller_handoff(const std::string&) const { throw std::runtime_error("Simulation support is not built."); }
std::optional<PhysicalRecoveryObservation> Runtime::physical_recovery(const std::string&) const { throw std::runtime_error("Simulation support is not built."); }
std::optional<ProceduralPoseObservation> Runtime::procedural_pose(const std::string&) const { throw std::runtime_error("Simulation support is not built."); }
std::optional<PhysicalRigPartObservation> Runtime::physical_part(const std::string&,const std::string&) const { throw std::runtime_error("Simulation support is not built."); }
std::optional<RuntimeAnimationLayerState> Runtime::animation_layer(const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeIkState> Runtime::ik(const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
const RuntimeFootstepState* Runtime::footsteps(const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeGroundingCommand> Runtime::grounding(const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeCharacterStanceState> Runtime::character_stance(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeRootMotionState> Runtime::root_motion(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
RuntimeNavigationPath Runtime::navigation_path(const RuntimeNavigationRequest&) const { throw std::runtime_error("Simulation is not built."); }
const water::Region* Runtime::water_region() const noexcept { return nullptr; }
std::optional<RuntimeWaterBody> Runtime::water_body(const std::string&) const { return std::nullopt; }
const snow::Region* Runtime::snow_region() const noexcept { return nullptr; }
const snow::State* Runtime::snow_state() const noexcept { return nullptr; }
const snow::FootReleaseState* Runtime::snow_foot_releases() const noexcept { return nullptr; }
std::optional<WeatherWindSample> Runtime::weather_wind() const noexcept { return std::nullopt; }
const wetness::State* Runtime::wetness_state() const noexcept { return nullptr; }
const wetness::Profile* Runtime::wetness_profile(const std::string&) const noexcept { return nullptr; }
RuntimeParticleObservation Runtime::particle_observation() const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeRayHit> Runtime::raycast(const RuntimeRay&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeRayHit> Runtime::raycast_surface(const RuntimeRay&) const { throw std::runtime_error("Simulation is not built."); }
RuntimeIkClearance Runtime::ik_clearance(const RuntimeIkClearanceRequest&) const {throw std::runtime_error("Simulation is not built.");}
std::vector<RuntimePoseSegmentClearance> Runtime::pose_clearance(std::span<const RuntimePoseClearanceSegment>,
    const std::vector<std::string>&) const {throw std::runtime_error("Simulation is not built.");}
ReleasedItemAim Runtime::aim_released_item(const RuntimeRay&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<CapsuleCastHit> Runtime::capsule_cast(const CapsuleCastRequest&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeHitResult> Runtime::hit_test(const RuntimeRay&) const { throw std::runtime_error("Simulation is not built."); }
void Runtime::gameplay_player_preferences_host(std::shared_ptr<GameplayPlayerPreferences>) { throw std::runtime_error("Simulation is not built."); }
bool Runtime::commit_gameplay_player_preferences() noexcept { return false; }
void Runtime::gameplay_save_host(GameplaySaveEpoch,const GameplaySaveLedger*) { throw std::runtime_error("Simulation is not built."); }
GameplaySaveQueue& Runtime::gameplay_saves() { throw std::runtime_error("Simulation is not built."); }
const GameplaySaveQueue& Runtime::gameplay_saves() const { throw std::runtime_error("Simulation is not built."); }
std::uint64_t Runtime::gameplay_revision() const { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::gameplay_inspect() const { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::gameplay_callback_metrics() const { throw std::runtime_error("Simulation is not built."); }
std::string Runtime::gameplay_memory_snapshot() const { throw std::runtime_error("Simulation is not built."); }
void Runtime::gameplay_load(const GameplayConfig&,const std::string&) { throw std::runtime_error("Simulation is not built."); }
void Runtime::gameplay_edit(const std::string&) { throw std::runtime_error("Simulation is not built."); }
const std::vector<components::Schema>& Runtime::component_schemas() const { throw std::runtime_error("Simulation is not built."); }
std::uint64_t Runtime::component_revision() const { throw std::runtime_error("Simulation is not built."); }
const ui::Model& Runtime::ui_model() const { throw std::runtime_error("Simulation is not built."); }
void Runtime::ui_edit(std::uint64_t,const std::vector<ui::Edit>&,std::optional<std::string>) { throw std::runtime_error("Simulation is not built."); }
std::uint64_t Runtime::control_sequence() const { throw std::runtime_error("Simulation is not built."); }
RuntimeControlResult Runtime::control(std::uint64_t,std::uint64_t,const std::string&) { throw std::runtime_error("Simulation is not built."); }
std::optional<components::Payload> Runtime::component_read(const std::string&,const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::vector<std::string> Runtime::component_query(const std::string&,const std::string&,std::uint32_t) const { throw std::runtime_error("Simulation is not built."); }
void Runtime::component_edit(const std::string&,const std::string&,const components::Payload&) { throw std::runtime_error("Simulation is not built."); }
const SoundState& Runtime::sound_state() const { throw std::runtime_error("Simulation is not built."); }
AudioSnapshot Runtime::audio_snapshot(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
SceneLighting Runtime::lighting() const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeCameraPoseState> Runtime::camera_pose(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<RuntimeCameraLensState> Runtime::camera_lens(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
RuntimeCameraState Runtime::camera_state(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
std::optional<SceneObject> Runtime::indexed_drawable(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
SceneSnapshot Runtime::snapshot() const { throw std::runtime_error("Simulation is not built."); }
SceneSnapshot Runtime::snapshot(const std::string&) const { throw std::runtime_error("Simulation is not built."); }
SceneSnapshot Runtime::snapshot(const std::string&,const RuntimeCameraPose&,const std::optional<RuntimeCameraPose>&) const { throw std::runtime_error("Simulation is not built."); }
void Runtime::append_particles(SceneSnapshot&) const { throw std::runtime_error("Simulation is not built."); }
}

namespace poima { std::optional<PhysicalRigDriveObservation> Runtime::physical_drive(const std::string&,const std::string&) const { throw std::runtime_error("Simulation support is not built."); } }
namespace poima { std::optional<PhysicalRigAnimationObservation> Runtime::physical_animation(const std::string&) const { throw std::runtime_error("Simulation support is not built."); } }
