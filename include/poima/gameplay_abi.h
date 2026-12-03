// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef _WIN32
#define POIMA_CALL __cdecl
#else
#define POIMA_CALL
#endif
// Call version 1, services version 7, 64-bit Windows/Linux. POD only; borrowed pointers never escape a
// callback. Engine owns state and services. No exceptions cross this boundary.
typedef struct PoimaEntityId { uint64_t high,low; } PoimaEntityId;
typedef struct PoimaTemplateId { uint64_t high,low; } PoimaTemplateId;
typedef struct PoimaGameTransform { double position[3],rotation[4],scale[3]; } PoimaGameTransform;
typedef struct PoimaGameEntity { double world[16],velocity[3]; uint32_t motion,remaining_ticks; } PoimaGameEntity;
typedef struct PoimaGameRay { double origin[3],direction[3],distance; const PoimaEntityId* ignore; uint32_t ignore_count,reserved; } PoimaGameRay;
typedef struct PoimaGameHit { PoimaEntityId entity; double fraction,distance,position[3],normal[3]; uint32_t hit,normal_valid; } PoimaGameHit;
typedef struct PoimaGameMotion { PoimaEntityId entity; double position[3],rotation[4]; uint32_t duration_ticks,reserved; } PoimaGameMotion;
typedef struct PoimaGameInput { PoimaEntityId entity; float move[2],look[2]; uint32_t buttons,reserved; } PoimaGameInput; // jump=1, use=2; edges
typedef struct PoimaGameSound { PoimaEntityId emitter;uint64_t voice;float gain;uint32_t stop; } PoimaGameSound;
// clip=-1 selects the authored rest pose. Flags are uint32 values 0 or 1.
typedef struct PoimaGameAnimationCommand {
    PoimaEntityId entity;double time,speed;int32_t clip;uint32_t loop,playing,blend_ticks;
} PoimaGameAnimationCommand;
typedef struct PoimaGameAnimationTransition {
    uint64_t start_tick;double weight,source_time,source_speed;
    uint32_t duration_ticks,elapsed_ticks;int32_t source_clip;
    uint32_t source_frozen,source_loop,source_playing;
} PoimaGameAnimationTransition;
typedef struct PoimaGameAnimationState {
    PoimaEntityId entity;double time,speed,duration;int32_t clip;
    uint32_t present,loop,playing,transition_present,reserved;
    PoimaGameAnimationTransition transition;
} PoimaGameAnimationState;
// Opt-in animation_inertial_v1 extension. Version 1 prefixes are borrowed;
// bytes must cover the known POD and reserved must be zero. Mode 0 is
// crossfade, mode 1 is inertial. The baseline PODs above remain unchanged.
typedef struct PoimaGameAnimationCommandV1 {
    uint32_t version,bytes;PoimaGameAnimationCommand command;
    uint32_t transition_mode,reserved;
} PoimaGameAnimationCommandV1;
typedef struct PoimaGameAnimationStateV1 {
    uint32_t version,bytes;PoimaGameAnimationState state;
    uint32_t transition_mode,reserved;
} PoimaGameAnimationStateV1; // Mode is meaningful only when state.transition_present is 1.
// Opt-in animation_layers_v1 requires animation_inertial_v1. Slots are frozen
// authored 1..4. Layer mode is override=0/additive=1; reserved must be zero.
typedef struct PoimaGameAnimationLayerCommandV1 {
    uint32_t version,bytes;PoimaGameAnimationCommand command;
    uint32_t transition_mode,slot;double weight;
    uint32_t weight_blend_ticks,reserved;
} PoimaGameAnimationLayerCommandV1;
typedef struct PoimaGameAnimationLayerStateV1 {
    uint32_t version,bytes;PoimaGameAnimationState state;
    uint32_t transition_mode,slot,layer_mode,mask_nodes;
    double weight,target_weight;uint64_t weight_start_tick;
    uint32_t weight_duration_ticks,weight_elapsed_ticks;
    double weight_source,weight_target;
    uint32_t weight_transition_present,reserved;
} PoimaGameAnimationLayerStateV1;
// Independent opt-in character_input_v1. Tick-only intent, borrowed for one
// callback; exact version1/48 bytes. Flags bit0=jump; no use/unknown bits.
typedef struct PoimaGameCharacterInputV1 {
    uint32_t version,bytes;PoimaEntityId entity;
    float move[2],look[2];uint32_t flags,reserved;
} PoimaGameCharacterInputV1;
// Save control plane. Numeric kind/state/rejection values match gameplay_save.hpp.
// Slots are borrowed bounded ASCII bytes (no required trailing NUL). Ticket
// epoch words are opaque bit patterns; sequence is positive and JSON-safe.
typedef struct PoimaGameSaveTicket { uint64_t high,low,sequence; } PoimaGameSaveTicket;
typedef struct PoimaGameSaveRequest {
    uint32_t kind,slot_bytes;const char* slot;uint64_t expected_generation;
    uint32_t has_expected_generation,allow_recovery;
} PoimaGameSaveRequest;
typedef struct PoimaGameSaveEnqueue { PoimaGameSaveTicket ticket;uint32_t rejection,reserved; } PoimaGameSaveEnqueue;
typedef struct PoimaGameSaveResult {
    PoimaGameSaveTicket ticket;uint32_t kind,state;
    uint64_t requested_tick,committed_tick,generation;uint32_t recovered;int32_t error_code;
    uint64_t restored_high,restored_low,restored_tick;char diagnostic[256];
} PoimaGameSaveResult;
typedef struct PoimaGameSaveInfo {
    uint64_t high,low,configuration_generation;uint32_t enabled,restore_present;
    PoimaGameSaveTicket initiating_ticket;
    uint64_t destination_high,destination_low,committed_source_tick,restored_tick,generation;
    uint32_t recovered,reserved;
} PoimaGameSaveInfo;
typedef struct PoimaGameError { char text[2048]; } PoimaGameError;
// Canonical generated component wire binding; reserved must be zero.
typedef struct PoimaGameComponentType {
    PoimaEntityId type;uint64_t fingerprint[4];uint32_t bytes,reserved;
} PoimaGameComponentType;
// Logical UI IDs are separate from scene entity handles. All text is borrowed
// bounded UTF-8; UI reads see committed state, writes publish after callback.
typedef struct PoimaUiId { uint64_t high,low; } PoimaUiId;
typedef struct PoimaGameUiState {
    uint64_t revision;uint32_t kind,visible,enabled,effective_visible,effective_enabled,eligible,text_bytes,reserved;
} PoimaGameUiState;
typedef struct PoimaGameUiPatch {
    PoimaUiId id;const char* text;uint32_t text_bytes,mask,visible,enabled;
} PoimaGameUiPatch; // mask text=1, visible=2, enabled=4
typedef struct PoimaGameUiModalEdit { PoimaUiId id;uint32_t change,reserved; } PoimaGameUiModalEdit;
typedef struct PoimaGameUiControlEvent {
    PoimaUiId element;uint64_t sequence;uint32_t action_bytes,reserved;char action[128];
} PoimaGameUiControlEvent;
typedef struct PoimaGameServices {
    uint32_t version,bytes; void* context;
    int32_t (POIMA_CALL *entity)(void*,const PoimaEntityId*,PoimaGameEntity*,PoimaGameError*);
    int32_t (POIMA_CALL *raycast)(void*,const PoimaGameRay*,PoimaGameHit*,PoimaGameError*);
    int32_t (POIMA_CALL *move)(void*,const PoimaGameMotion*,PoimaGameError*);
    int32_t (POIMA_CALL *sound)(void*,const PoimaGameSound*,uint64_t*,PoimaGameError*);
    // Prefixes remain unchanged; v7 requires a matching rebuilt bridge/module.
    int32_t (POIMA_CALL *animation_get)(void*,const PoimaEntityId*,PoimaGameAnimationState*,PoimaGameError*);
    int32_t (POIMA_CALL *animation_set)(void*,const PoimaGameAnimationCommand*,PoimaGameError*);
    int32_t (POIMA_CALL *save_info)(void*,PoimaGameSaveInfo*,PoimaGameError*);
    int32_t (POIMA_CALL *save_request)(void*,const PoimaGameSaveRequest*,PoimaGameSaveEnqueue*,PoimaGameError*);
    int32_t (POIMA_CALL *save_result)(void*,const PoimaGameSaveTicket*,PoimaGameSaveResult*,PoimaGameError*);
    int32_t (POIMA_CALL *component_query)(void*,const PoimaGameComponentType*,const PoimaEntityId*,PoimaEntityId*,uint32_t,uint32_t*,PoimaGameError*);
    int32_t (POIMA_CALL *component_get)(void*,const PoimaGameComponentType*,const PoimaEntityId*,void*,uint32_t,uint32_t*,PoimaGameError*);
    int32_t (POIMA_CALL *component_set)(void*,const PoimaGameComponentType*,const PoimaEntityId*,const void*,uint32_t,PoimaGameError*);
    int32_t (POIMA_CALL *entity_alive)(void*,const PoimaEntityId*,uint32_t*,PoimaGameError*);
    // A null transform selects the frozen recipe transform. Spawn returns a
    // reserved ID; membership publishes after Tick. Template reads are frozen.
    int32_t (POIMA_CALL *spawn)(void*,const PoimaTemplateId*,const PoimaGameTransform*,PoimaEntityId*,PoimaGameError*);
    int32_t (POIMA_CALL *despawn)(void*,const PoimaEntityId*,PoimaGameError*);
    int32_t (POIMA_CALL *template_component_get)(void*,const PoimaGameComponentType*,const PoimaTemplateId*,void*,uint32_t,uint32_t*,PoimaGameError*);
    int32_t (POIMA_CALL *ui_get)(void*,const PoimaUiId*,PoimaGameUiState*,char*,uint32_t,uint32_t*,PoimaGameError*);
    int32_t (POIMA_CALL *ui_edit)(void*,const PoimaGameUiPatch*,uint32_t,const PoimaGameUiModalEdit*,PoimaGameError*);
    int32_t (POIMA_CALL *control_info)(void*,PoimaGameUiControlEvent*,PoimaGameError*);
    int32_t (POIMA_CALL *control_request)(void*,uint32_t,PoimaGameError*); // Resume=1, Pause=2
} PoimaGameServices;
// A real 192-byte allocation, provided only through explicit negotiation.
// Legacy modules receive a separate bounded 176-byte baseline view.
typedef struct PoimaGameAnimationServicesV1 {
    PoimaGameServices baseline;
    // Initialize the output version/bytes/reserved before this read. Success
    // writes exactly the known 136-byte prefix, including version 1/bytes 136.
    int32_t (POIMA_CALL *animation_get_extended)(void*,const PoimaEntityId*,PoimaGameAnimationStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *animation_set_extended)(void*,const PoimaGameAnimationCommandV1*,PoimaGameError*);
} PoimaGameAnimationServicesV1;
// A real 208-byte allocation. Older negotiated views remain exactly 176/192.
typedef struct PoimaGameAnimationLayerServicesV1 {
    PoimaGameAnimationServicesV1 animation;
    // Caller initializes version/bytes/reserved; success writes exactly the
    // known 200-byte prefix. Valid missing slots return state.present=0.
    int32_t (POIMA_CALL *animation_layer_get)(void*,const PoimaEntityId*,uint32_t,PoimaGameAnimationLayerStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *animation_layer_set)(void*,const PoimaGameAnimationLayerCommandV1*,PoimaGameError*);
} PoimaGameAnimationLayerServicesV1;
// Independent 216-byte character extension. Animation tails are accessible
// only when separately declared; older views remain exactly 176/192/208 bytes.
typedef struct PoimaGameCharacterServicesV1 {
    PoimaGameAnimationLayerServicesV1 animation;
    int32_t (POIMA_CALL *character_input)(void*,const PoimaGameCharacterInputV1*,PoimaGameError*);
} PoimaGameCharacterServicesV1;
// Independent immutable navigation query extension. Named opt-in does not
// grant access to intermediate animation or character callbacks.
typedef struct PoimaGameNavigationRequestV1 {
    uint32_t version,bytes;
    PoimaEntityId agent;
    float goal[3],extents[3];
    uint32_t max_polygons,max_corners,max_nodes,reserved;
} PoimaGameNavigationRequestV1;
typedef struct PoimaGameNavigationPointV1 { float position[3]; } PoimaGameNavigationPointV1;
typedef struct PoimaGameNavigationResultV1 {
    uint32_t version,bytes;
    uint64_t asset[4]; // SHA-256 as four big-endian hexadecimal words.
    uint32_t status,flags,corner_count,polygons;
    float requested_start[3],projected_start[3],projected_end[3],reachable_end[3];
    double start_projection_distance,end_projection_distance;
    uint32_t reserved[2];
} PoimaGameNavigationResultV1;
typedef struct PoimaGameNavigationServicesV1 {
    PoimaGameCharacterServicesV1 character;
    // Tick-only, <=8 attempts. Caller initializes version/bytes/reserved.
    // Success writes the known 128-byte result prefix and actual corners only.
    // Failure leaves both output buffers unchanged. Capacity must be 2..256.
    int32_t (POIMA_CALL *navigation_path)(void*,const PoimaGameNavigationRequestV1*,
        PoimaGameNavigationPointV1*,uint32_t,PoimaGameNavigationResultV1*,PoimaGameError*);
} PoimaGameNavigationServicesV1;
// Independent opt-in: hierarchical_instances_v1. The preceding callbacks are
// granted only by their own named features, not by this larger allocation.
typedef struct PoimaGameInstanceServicesV1 {
    PoimaGameNavigationServicesV1 navigation;
    // Tick: committed instances and noncanceled reserved births. Control:
    // committed instances only. Local IDs are nonzero recipe-node identities.
    // Output is cleared before validation; failure never returns a live handle.
    int32_t (POIMA_CALL *instance_node)(void*,const PoimaEntityId*,const PoimaEntityId*,PoimaEntityId*,PoimaGameError*);
} PoimaGameInstanceServicesV1;
// Fixed registry bits: FOV, sensitivity X/Y, invert X/Y, UI scale,
// samples, frame slots, master gain. Unknown bits and unused patch values
// must be zero. Booleans are exactly 0 or 1; no numeric coercion.
typedef struct PoimaGamePreferenceValuesV1 {
    double vertical_fov,sensitivity_x,sensitivity_y,ui_scale,master_gain;
    uint32_t invert_x,invert_y,samples,frames_in_flight;
} PoimaGamePreferenceValuesV1;
enum PoimaGamePreferenceSource {
    PoimaPreferenceSourceNone=0,PoimaPreferenceSourceAuthoredCamera=1,
    PoimaPreferenceSourceInputProfile=2,PoimaPreferenceSourceWindowDensity=3,
    PoimaPreferenceSourceEngineDefault=4,PoimaPreferenceSourceSettingsProfile=5,
    PoimaPreferenceSourceSessionOverride=6,PoimaPreferenceSourceExplicitOption=7,
    PoimaPreferenceSourceLiveOverride=8
};
enum PoimaGamePreferenceAudioOutcome {
    PoimaPreferenceAudioDisabled=0,PoimaPreferenceAudioNotInitialized=1,
    PoimaPreferenceAudioSinkGainVerified=2,PoimaPreferenceAudioApplyFailed=3,
    PoimaPreferenceAudioInitializationFailed=4
};
enum PoimaGamePreferenceRejection {
    PoimaPreferenceRejectionNone=0,PoimaPreferenceRejectionUnavailable=1,
    PoimaPreferenceRejectionStaleOwner=2,PoimaPreferenceRejectionStaleRevision=3,
    PoimaPreferenceRejectionReplay=4,PoimaPreferenceRejectionBusy=5,
    PoimaPreferenceRejectionInvalid=6,PoimaPreferenceRejectionCapacity=7,
    PoimaPreferenceRejectionUnknownTicket=8
};
enum PoimaGamePreferenceResultState {
    PoimaPreferenceResultUnknown=0,PoimaPreferenceResultStaged=1,
    PoimaPreferenceResultAccepted=2
};
typedef struct PoimaGamePreferenceSnapshotV1 {
    uint32_t version,bytes,available,replay;
    PoimaEntityId owner;
    uint64_t revision;
    uint32_t override_mask,value_mask;
    PoimaGamePreferenceValuesV1 values;
    uint32_t sources[9];
    uint32_t next_samples,next_frames,observation_mask,audio_outcome,reserved;
    uint64_t observed_revision,applied_revision,presented_revision;
    double effective_fov,effective_ui_scale,requested_gain,sink_gain;
} PoimaGamePreferenceSnapshotV1;
typedef struct PoimaGamePreferencePatchV1 {
    uint32_t version,bytes;
    PoimaEntityId owner;
    uint64_t expected_revision;
    uint32_t set_mask,reset_mask;
    PoimaGamePreferenceValuesV1 values;
    uint64_t reserved;
} PoimaGamePreferencePatchV1;
typedef struct PoimaGamePreferenceTicket { uint64_t high,low,sequence; } PoimaGamePreferenceTicket;
typedef struct PoimaGamePreferenceEnqueueV1 {
    uint32_t version,bytes;
    PoimaGamePreferenceTicket ticket;
    uint32_t rejection,reserved;
} PoimaGamePreferenceEnqueueV1;
typedef struct PoimaGamePreferenceResultV1 {
    uint32_t version,bytes;
    PoimaGamePreferenceTicket ticket;
    uint32_t state,rejection;
    uint64_t accepted_revision;
    int32_t error_code;
    uint32_t reserved;
} PoimaGamePreferenceResultV1;
// Independent player_preferences_v1 opt-in; a larger prefix does not grant
// any intermediate feature. Output callers initialize version/bytes/reserved.
// Reads use cached owner observations. Patches stage intent only; accepted
// results do not assert device application or presentation.
typedef struct PoimaGamePlayerPreferenceServicesV1 {
    PoimaGameInstanceServicesV1 instances;
    int32_t (POIMA_CALL *preference_snapshot)(void*,PoimaGamePreferenceSnapshotV1*,PoimaGameError*);
    int32_t (POIMA_CALL *preference_patch)(void*,const PoimaGamePreferencePatchV1*,PoimaGamePreferenceEnqueueV1*,PoimaGameError*);
    int32_t (POIMA_CALL *preference_result)(void*,const PoimaGamePreferenceTicket*,PoimaGamePreferenceResultV1*,PoimaGameError*);
} PoimaGamePlayerPreferenceServicesV1;
// Independent input_actions_v1: Tick-only cached input, not a movement command.
// Names are borrowed ASCII [a-z][a-z0-9_.-]{0,63}, without a trailing NUL.
// Caller initializes version=1/bytes=16/reserved=0. Success writes exactly
// this POD; flags bit0=held, bit1=pressed, bit2=released, bit3=present.
// A valid live entity without that named record returns flags=0. Invalid
// entities/names and calls outside Tick fail without changing the output.
typedef struct PoimaGameInputActionV1 {
    uint32_t version,bytes,flags,reserved;
} PoimaGameInputActionV1;
// A larger prefix grants no intermediate feature without its own declaration.
typedef struct PoimaGameInputActionServicesV1 {
    PoimaGamePlayerPreferenceServicesV1 preferences;
    int32_t (POIMA_CALL *input_action)(void*,const PoimaEntityId*,const char*,uint32_t,PoimaGameInputActionV1*,PoimaGameError*);
} PoimaGameInputActionServicesV1;
// Independent hit_regions_v1, Tick-only query. Caller initializes version=1,
// bytes>=192 and reserved=0. Success writes the known 192-byte POD only.
// A miss is zero except version/bytes. Region names are bounded ASCII
// [a-z][a-z0-9_.-]{0,63}, without a trailing NUL; body hits have no region.
typedef struct PoimaGameHitRegionResultV1 {
    uint32_t version,bytes;PoimaGameHit hit;PoimaEntityId region_entity;
    uint32_t region_name_bytes,triangle_present,triangle,reserved;
    char region_name[64];
} PoimaGameHitRegionResultV1;
typedef struct PoimaGameHitRegionServicesV1 {
    PoimaGameInputActionServicesV1 actions;
    int32_t (POIMA_CALL *hit_test)(void*,const PoimaGameRay*,PoimaGameHitRegionResultV1*,PoimaGameError*);
} PoimaGameHitRegionServicesV1;
// Independent animation_ik_v1. Complete controls stage during Tick; getters
// return committed state only. Coordinates are World(0) or Rig(1), not directions.
typedef struct PoimaGameTwoBoneIkCommandV1 {
    uint32_t version,bytes;PoimaEntityId entity;
    uint32_t slot,enabled,space,reserved;
    double weight,target[3],pole[3];
} PoimaGameTwoBoneIkCommandV1;
// Canonical absent state is zero except version=1/bytes=160. Callers initialize
// those headers and zero reserved fields. Hosts write exactly the known POD.
typedef struct PoimaGameTwoBoneIkStateV1 {
    uint32_t version,bytes,present,slot;PoimaEntityId entity;
    uint32_t root,middle,end,enabled,space,reserved;
    double weight,target[3],pole[3],end_position[3],target_error;
    uint32_t clamped,pole_fallback;uint64_t reserved_tail;
} PoimaGameTwoBoneIkStateV1;
typedef struct PoimaGameTwoBoneIkServicesV1 {
    PoimaGameHitRegionServicesV1 regions;
    int32_t (POIMA_CALL *ik_get)(void*,const PoimaEntityId*,uint32_t,PoimaGameTwoBoneIkStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *ik_set)(void*,const PoimaGameTwoBoneIkCommandV1*,PoimaGameError*);
} PoimaGameTwoBoneIkServicesV1;
// operation6 invokes Control at unchanged tick; inputs/count must be null/zero.
// Independent animation_root_motion_v1. Reads observe the last committed
// physical interval; setters stage only persistent enable controls during Tick.
typedef struct PoimaGameRootMotionCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity; uint32_t enabled,reserved;
} PoimaGameRootMotionCommandV1;
typedef struct PoimaGameRootMotionStateV1 {
    uint32_t version,bytes,present,reserved; PoimaEntityId entity,actor;
    uint32_t node,mode,enabled,yaw; uint64_t from_tick,to_tick;
    double local_delta[3],yaw_delta,world_requested[3],world_applied[3],applied_yaw,translation_error;
} PoimaGameRootMotionStateV1;
typedef struct PoimaGameRootMotionServicesV1 {
    PoimaGameTwoBoneIkServicesV1 ik;
    int32_t (POIMA_CALL *root_motion_get)(void*,const PoimaEntityId*,PoimaGameRootMotionStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *root_motion_set)(void*,const PoimaGameRootMotionCommandV1*,PoimaGameError*);
} PoimaGameRootMotionServicesV1;

/* Independent camera_lens_v1 tail. Channels bit0=world, bit1=viewmodel. */
typedef struct PoimaGameCameraLensV1 { double vertical_fov,near_plane,far_plane; } PoimaGameCameraLensV1;
typedef struct PoimaGameCameraLensCommandV1 {
    uint32_t version,bytes;PoimaEntityId entity;uint32_t channels,reserved;
    PoimaGameCameraLensV1 world,viewmodel;
} PoimaGameCameraLensCommandV1;
typedef struct PoimaGameCameraLensStateV1 {
    uint32_t version,bytes,present,flags;PoimaEntityId entity;
    PoimaGameCameraLensV1 world,viewmodel,authored_world;
} PoimaGameCameraLensStateV1;
typedef struct PoimaGameCameraLensServicesV1 {
    PoimaGameRootMotionServicesV1 root_motion;
    int32_t (POIMA_CALL *camera_lens_get)(void*,const PoimaEntityId*,PoimaGameCameraLensStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *camera_lens_set)(void*,const PoimaGameCameraLensCommandV1*,PoimaGameError*);
} PoimaGameCameraLensServicesV1;

/* Independent character_stance_v1 tail; crouch/flags are canonical uint32 values. */
typedef struct PoimaGameCharacterStanceCommandV1 {
    uint32_t version,bytes;PoimaEntityId entity;uint32_t crouch,reserved;
} PoimaGameCharacterStanceCommandV1;
typedef struct PoimaGameCharacterStanceStateV1 {
    uint32_t version,bytes;PoimaEntityId entity;
    uint32_t present,flags,ground_state;
    float radius,standing_height,crouched_height,height,speed,camera_drop;
    uint32_t reserved;
} PoimaGameCharacterStanceStateV1;
typedef struct PoimaGameCharacterStanceServicesV1 {
    PoimaGameCameraLensServicesV1 camera_lens;
    int32_t (POIMA_CALL *character_stance_get)(void*,const PoimaEntityId*,PoimaGameCharacterStanceStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *character_stance_set)(void*,const PoimaGameCharacterStanceCommandV1*,PoimaGameError*);
} PoimaGameCharacterStanceServicesV1;


// animation_ik_end_orientation_v1: V1 point prefixes retain every offset.
// Header version=2 identifies these complete replacements. Present=0 requires
// the entire appended payload to be zero. Goal rotation is always rig-space.
typedef struct PoimaGameTwoBoneIkCommandV2 {
    PoimaGameTwoBoneIkCommandV1 point;
    uint32_t end_orientation_present,reserved_end_orientation;
    double end_rotation[4],end_weight;
} PoimaGameTwoBoneIkCommandV2;
typedef struct PoimaGameTwoBoneIkStateV2 {
    PoimaGameTwoBoneIkStateV1 point;
    uint32_t end_orientation_present,reserved_end_orientation;
    double end_rotation[4],end_weight,actual_end_rotation[4],end_angular_error;
} PoimaGameTwoBoneIkStateV2;
// Version 2 of ik_get (the point-IK callback). The same caller-owned payload
// carries a proposed point pose in and a clearance witness out.
typedef struct PoimaGameIkClearanceV2 {
    uint32_t version, bytes;
    double radii[2], weight, target[3], pole[3];
    const PoimaEntityId* ignore;
    uint32_t ignore_count, space, enabled, reserved;
    uint32_t segment, interval;
    PoimaEntityId obstacle;
    double fraction, penetration_depth;
    double candidate[9], current[9];
} PoimaGameIkClearanceV2;
typedef struct PoimaGameTwoBoneIkOrientationServicesV1 {
    PoimaGameCharacterStanceServicesV1 character_stance;
    int32_t (POIMA_CALL *ik_orientation_get)(void*,const PoimaEntityId*,uint32_t,PoimaGameTwoBoneIkStateV2*,PoimaGameError*);
    int32_t (POIMA_CALL *ik_orientation_set)(void*,const PoimaGameTwoBoneIkCommandV2*,PoimaGameError*);
} PoimaGameTwoBoneIkOrientationServicesV1;


// animation_grounding_control_v1: requested automatic controls, not contact weight.
typedef struct PoimaGameGroundingCommandV1 {
    uint32_t version,bytes;
    PoimaEntityId entity;
    uint32_t slot,enabled;
    double weight;
    uint64_t reserved;
} PoimaGameGroundingCommandV1;
typedef struct PoimaGameGroundingStateV1 {
    uint32_t version,bytes,present,reserved;
    PoimaEntityId entity;
    uint32_t slot,enabled;
    double weight;
} PoimaGameGroundingStateV1;
typedef struct PoimaGameGroundingServicesV1 {
    PoimaGameTwoBoneIkOrientationServicesV1 orientation;
    int32_t (POIMA_CALL *grounding_get)(void*,const PoimaEntityId*,uint32_t,PoimaGameGroundingStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *grounding_set)(void*,const PoimaGameGroundingCommandV1*,PoimaGameError*);
} PoimaGameGroundingServicesV1;

// animation_rate_v1: speed-only base/configured-layer control; no seek or fade reset.
typedef struct PoimaGameAnimationRateCommandV1 {
    uint32_t version,bytes;
    PoimaEntityId entity;
    uint32_t layer,reserved; // 0=base, 1..4=configured layer
    double speed;
} PoimaGameAnimationRateCommandV1;
typedef struct PoimaGameAnimationRateServicesV1 {
    PoimaGameGroundingServicesV1 grounding;
    int32_t (POIMA_CALL *animation_rate_set)(void*,const PoimaGameAnimationRateCommandV1*,PoimaGameError*);
} PoimaGameAnimationRateServicesV1;

/* camera_pose_v1: additive local rigid poses; channels bit0=world, bit1=viewmodel. */
typedef struct PoimaGameCameraPoseV1 { double position[3],rotation[4]; } PoimaGameCameraPoseV1;
typedef struct PoimaGameCameraPoseCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity; uint32_t channels,reserved;
    PoimaGameCameraPoseV1 world,viewmodel;
} PoimaGameCameraPoseCommandV1;
typedef struct PoimaGameCameraPoseStateV1 {
    uint32_t version,bytes,present,flags; PoimaEntityId entity;
    PoimaGameCameraPoseV1 world,viewmodel;
    /* Committed base camera world matrix without any ancestor/local camera
       pose effects. Native look, stance, physical motion remain included. */
    double base_world[16];
} PoimaGameCameraPoseStateV1;
typedef struct PoimaGameCameraPoseServicesV1 {
    PoimaGameAnimationRateServicesV1 animation_rate;
    int32_t (POIMA_CALL *camera_pose_get)(void*,const PoimaEntityId*,PoimaGameCameraPoseStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *camera_pose_set)(void*,const PoimaGameCameraPoseCommandV1*,PoimaGameError*);
} PoimaGameCameraPoseServicesV1;

/* capsule_cast_v1: fixed-orientation capsule (local Y), translated from position.
 * half_height excludes spherical caps; zero selects a sphere. Zero distance
 * performs an overlap query. Inputs/results accept larger advertised prefixes;
 * only the known bytes are read/written and opaque tails remain untouched.
 * flags: bit0 initial overlap/touch, bit1 normal present, bit2 triangle present.
 * A miss has present=0 and every payload byte after the header is zero. */
typedef struct PoimaGameCapsuleCastRequestV1 {
    uint32_t version,bytes;
    double position[3],rotation[4],radius,half_height,direction[3],distance;
    const PoimaEntityId* ignore;
    uint32_t ignore_count,reserved;
} PoimaGameCapsuleCastRequestV1;
typedef struct PoimaGameCapsuleCastResultV1 {
    uint32_t version,bytes,present,flags;
    PoimaEntityId entity;
    double fraction,distance,point_on_query[3],point_on_obstacle[3],normal[3],penetration_depth;
    uint32_t triangle,reserved;
    uint64_t reserved_tail;
} PoimaGameCapsuleCastResultV1;
typedef struct PoimaGameCapsuleQueryServicesV1 {
    PoimaGameCameraPoseServicesV1 camera_pose;
    int32_t (POIMA_CALL *capsule_cast)(void*,const PoimaGameCapsuleCastRequestV1*,PoimaGameCapsuleCastResultV1*,PoimaGameError*);
} PoimaGameCapsuleQueryServicesV1;

/* physical_rig_v1: optional Tick-only committed allocation reads and staged
 * writes. Epoch7 and every earlier table/layout are unchanged. Names are1..64
 * ASCII profile bytes, borrowed only during the callback and copied for writes.
 * Animated parts report their actual allocated/off-world COM state, never an
 * inferred live animation target. Output entity echoes the requested rig even
 * when absent; every other absent payload byte is zero. All V1 sizes are exact.
 * Part flags: enrolled1, active2, sleeping4, linear-at-cap8, angular-at-cap16.
 * Command flags: activate1, localized impulse2. Impulse does not implicitly
 * activate; both flags may be combined. Absent impulse fields are canonical0. */
typedef struct PoimaGamePhysicalRigSummaryV1 {
    uint32_t version,bytes,present,mode; PoimaEntityId entity;
    uint32_t body_count,joint_count; uint64_t reserved;
} PoimaGamePhysicalRigSummaryV1;
typedef struct PoimaGamePhysicalRigPartRequestV1 {
    uint32_t version,bytes; PoimaEntityId entity;
    const char* part; uint32_t part_bytes,reserved;
} PoimaGamePhysicalRigPartRequestV1;
typedef struct PoimaGamePhysicalRigPartStateV1 {
    uint32_t version,bytes,present,flags; PoimaEntityId entity,node_entity;
    uint32_t node,body_id,part_bytes,reserved; char part[64];
    double position[3],rotation[4],linear_velocity[3],angular_velocity[3];
    double mass,inertia[9]; /* symmetric body-space row-major kg*m^2 */
    double max_linear_velocity,max_angular_velocity,linear_damping,angular_damping,friction,restitution;
    uint64_t reserved_tail;
} PoimaGamePhysicalRigPartStateV1;
typedef struct PoimaGamePhysicalRigCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity; uint32_t flags,reserved;
    const char* part; uint32_t part_bytes,reserved_name;
    double world_point[3],impulse[3];
} PoimaGamePhysicalRigCommandV1;
typedef struct PoimaGamePhysicalRigServicesV1 {
    PoimaGameCapsuleQueryServicesV1 capsule;
    int32_t (POIMA_CALL *physical_rig_summary)(void*,const PoimaEntityId*,PoimaGamePhysicalRigSummaryV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_part)(void*,const PoimaGamePhysicalRigPartRequestV1*,PoimaGamePhysicalRigPartStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_command)(void*,const PoimaGamePhysicalRigCommandV1*,PoimaGameError*);
} PoimaGamePhysicalRigServicesV1;

/* physical_rig_drive_v1 requires physical_rig_v1. Existing layouts and V1
 * command semantics are frozen. The new summary callback uses the same 48-byte
 * view with version=2 and modes Animated=0, Passive=1, Driven=2; the V1 callback
 * rejects Driven. Drive reads are committed and selective. A known joint without
 * authored drive configuration returns absent; an unknown joint is an error.
 * Absent output echoes entity and zeros every other payload byte. Setter inputs
 * are copied and join the ordered fixed-tick transaction; native admission owns
 * the shared unit-quaternion validation/canonicalization policy.
 * Only physical ownership admits drive writes; zero strength returns Passive
 * when no other joint is driven. No recovery to animation is implied. */
typedef struct PoimaGamePhysicalRigDriveRequestV1 {
    uint32_t version,bytes; PoimaEntityId entity;
    const char* joint; uint32_t joint_bytes,reserved;
} PoimaGamePhysicalRigDriveRequestV1;
typedef struct PoimaGamePhysicalRigDriveStateV1 {
    uint32_t version,bytes,present,reserved; PoimaEntityId entity;
    uint32_t joint_bytes,reserved_name; char joint[64];
    double target_rotation[4],strength,stiffness,damping,max_torque;
} PoimaGamePhysicalRigDriveStateV1;
typedef struct PoimaGamePhysicalRigDriveCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity;
    const char* joint; uint32_t joint_bytes,reserved;
    double target_rotation[4],strength;
} PoimaGamePhysicalRigDriveCommandV1;
typedef struct PoimaGamePhysicalRigDriveServicesV1 {
    PoimaGamePhysicalRigServicesV1 physical;
    int32_t (POIMA_CALL *physical_rig_summary_v2)(void*,const PoimaEntityId*,PoimaGamePhysicalRigSummaryV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_drive_get)(void*,const PoimaGamePhysicalRigDriveRequestV1*,PoimaGamePhysicalRigDriveStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_drive_set)(void*,const PoimaGamePhysicalRigDriveCommandV1*,PoimaGameError*);
} PoimaGamePhysicalRigDriveServicesV1;

/* physical_rig_animation_v1 requires both physical_rig_drive_v1 and
 * physical_rig_v1. Epoch 7 and every previous table/POD remain unchanged.
 * These six Tick-only callbacks operate on the independent target player,
 * never the ordinary source/visible animation clock. Base/layer getters reuse
 * their exact existing output PODs. The new setter accepts layer slot 0 for
 * base only (weight 1, weight_blend_ticks 0), or authored target slots 1..4.
 * Reusing animation PODs grants no ordinary animation, IK or input features.
 * Source reads are committed: known non-opted joints return canonical absence;
 * unknown joints reject. Present manual source has no sample payload. Present
 * animation source reports the canonical requested and fitted orientations;
 * the existing drive getter separately reports effective control and strength.
 * Source enum Manual=0, Animation=1; limit policy Strict=0, Fit=1.
 * Flags: sample_present=1, hinge_projected=2, twist_clamped=4, swing_clamped=8.
 * Manual flags/sample payload are zero; strict has no projection flags.
 * Names are borrowed portable ASCII spans for the call and copied for writes.
 * Absent source output echoes entity and zeros all other payload bytes.
 * All version/size/reserved values are exact. All setters join the existing
 * ordered tick transaction; source selection does not activate implicitly.
 * Manual selection retains the committed target and applies strength; zero
 * does not recover animation ownership. */
typedef struct PoimaGamePhysicalRigDriveSourceStateV1 {
    uint32_t version,bytes,present,flags; PoimaEntityId entity;
    uint32_t joint_bytes,reserved_name; char joint[64];
    uint32_t source,limit_policy; uint64_t sampled_tick;
    double requested_rotation[4],target_rotation[4],correction_radians,chart_condition;
    uint64_t reserved_tail;
} PoimaGamePhysicalRigDriveSourceStateV1;
typedef struct PoimaGamePhysicalRigDriveSourceCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity;
    const char* joint; uint32_t joint_bytes,reserved;
    uint32_t source,reserved_source; double strength;
} PoimaGamePhysicalRigDriveSourceCommandV1;
typedef struct PoimaGamePhysicalRigAnimationServicesV1 {
    PoimaGamePhysicalRigDriveServicesV1 drive;
    int32_t (POIMA_CALL *physical_rig_animation_get)(void*,const PoimaEntityId*,PoimaGameAnimationStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_animation_layer_get)(void*,const PoimaEntityId*,uint32_t,PoimaGameAnimationLayerStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_animation_set)(void*,const PoimaGameAnimationLayerCommandV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_animation_rate_set)(void*,const PoimaGameAnimationRateCommandV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_drive_source_get)(void*,const PoimaGamePhysicalRigDriveRequestV1*,PoimaGamePhysicalRigDriveSourceStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_rig_drive_source_set)(void*,const PoimaGamePhysicalRigDriveSourceCommandV1*,PoimaGameError*);
} PoimaGamePhysicalRigAnimationServicesV1;

/* physical_recovery_v1 requires only physical_rig_v1. The 512-byte epoch 7
 * view grants no implicit drive, target-player or ordinary animation rights.
 * Tick-only reads expose committed assessment, never a newly run query.
 * assessment_revision identifies the structural revision of those diagnostics.
 * Status: Locomotion0, HistoryUnavailable1, NotStanding2, NotUpright3,
 * Moving4, WrapperDisplaced5, MissingSupport6, MovingSupport7,
 * InvalidSupport8, ProxyBlocked9, MotorBlocked10, QueryBudget11,
 * InvalidNativeResult12, Stabilizing13, Ready14, Returned15, SoleOutOfRange16.
 * Flags: physical1, transition_active2, last_attempt_present4, returned_present8.
 * Support mask bits0/1 select exact raw native body IDs (not entity IDs).
 * Absent output echoes entity; all other payload is zero. Missing optional
 * ticks/IDs are zero. Exact versions/sizes, reserved and unknown bits reject.
 * Request stages an ordered guarded attempt, not guaranteed recovery. */
typedef struct PoimaGamePhysicalRecoveryStateV1 {
    uint32_t version,bytes,present,status; PoimaEntityId entity;
    uint64_t sampled_tick,generation,assessment_revision;
    uint32_t flags,stable_ticks,required_stable_ticks,last_attempt_result;
    uint64_t last_attempt_tick,returned_tick;
    double maximum_linear_speed,maximum_angular_speed,minimum_upright_dot,wrapper_distance,wrapper_angle;
    uint32_t support_bodies[2],support_mask,reserved;
} PoimaGamePhysicalRecoveryStateV1;
typedef struct PoimaGamePhysicalRecoveryCommandV1 {
    uint32_t version,bytes; PoimaEntityId entity; uint64_t reserved;
} PoimaGamePhysicalRecoveryCommandV1;
typedef struct PoimaGamePhysicalRecoveryServicesV1 {
    PoimaGamePhysicalRigAnimationServicesV1 animation;
    int32_t (POIMA_CALL *physical_recovery_get)(void*,const PoimaEntityId*,PoimaGamePhysicalRecoveryStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *physical_recovery_request)(void*,const PoimaGamePhysicalRecoveryCommandV1*,PoimaGameError*);
} PoimaGamePhysicalRecoveryServicesV1;

/* item_attachment_v1 adds two Tick-only callbacks. Get reads the committed
 * binding at the input tick. Set stages KeepWorld0, Snap1 or Reset2 for the
 * end of the tick. A zero anchor pins KeepWorld to world space. Unused
 * offset fields and the Reset anchor must be zero. A staged command may
 * still fail graph validation, in which case the step batch rolls back. */
typedef struct PoimaGameItemAttachmentStateV1 {
    uint32_t version,bytes,present,reserved;
    PoimaEntityId entity,anchor;
    uint64_t sampled_tick,structure_revision;
} PoimaGameItemAttachmentStateV1;
typedef struct PoimaGameItemAttachmentCommandV1 {
    uint32_t version,bytes;
    PoimaEntityId entity,anchor;
    uint32_t mode,reserved;
    double position[3],rotation[4],scale[3];
} PoimaGameItemAttachmentCommandV1;
/* item_attachment_contact_v1 additionally accepts version 2, 256 bytes,
 * with the KeepWorld mode and a live anchor. The two offsets are rigid. Both
 * limits are inclusive. A gap or unavailable angular comparison rejects the
 * batch after final movement. The callback and table allocation are unchanged. */
typedef struct PoimaGameItemAttachmentCommandV2 {
    PoimaGameItemAttachmentCommandV1 command;
    double item_position[3],item_rotation[4],anchor_position[3],anchor_rotation[4];
    double position_limit_m,rotation_limit_deg;
} PoimaGameItemAttachmentCommandV2;
/* item_attachment_surface_v1 accepts version 3 with 1..8 borrowed probes.
 * source_kind selects Vertex0 (zero barycentric) or Triangle1. A zero
 * target_count and null target_triangles select the whole target mesh.
 * The host copies the arrays during attachment_set; pointers are valid only
 * during that callback. The surface verdict uses the final proposed pose. */
typedef struct PoimaGameItemSurfaceProbeV1 {
    PoimaEntityId source,target;
    uint32_t source_index,source_kind,target_count,reserved;
    double barycentric[3],distance_limit_m;
    const uint32_t* target_triangles;
} PoimaGameItemSurfaceProbeV1;
typedef struct PoimaGameItemAttachmentCommandV3 {
    PoimaGameItemAttachmentCommandV2 contact;
    const PoimaGameItemSurfaceProbeV1* probes;
    uint32_t probe_count,reserved;
} PoimaGameItemAttachmentCommandV3;
/* item_attachment_pickup_clearance_v1 extends attachment_set version 7.
 * The arm uses a live manual IK chain ending at the receiving hand.
 * item_attachment_pickup_pose_v1 uses the same layout at version 8 and
 * additionally tries clear fallback poses when the final reach is blocked.
 * item_attachment_pickup_blend_v1 uses version 9 and checks intermediate poses.
 * item_attachment_pickup_steering_v1 uses version 10 and tries contact-guided targets.
 * item_attachment_pickup_hand_fallback_v1 uses version 11 and checks 1 mm
 * spheres at the posed grip sample sources before publishing a fallback. */
typedef struct PoimaGameItemPickupClearanceV7 {
    PoimaGameItemAttachmentCommandV3 sampled;
    PoimaEntityId rig;
    double radii[2];
    uint32_t slot,reserved;
} PoimaGameItemPickupClearanceV7;
/* item_attachment_pickup_orientation_v1 uses attachment_set version 12.
 * Sidecar entries correspond one-for-one with the borrowed V1 probes. Flags
 * bit 0 enables a minimum signed offset; bit 1 enables maximum normal dot.
 * Unused values and reserved fields are zero. The host copies all selectors. */
typedef struct PoimaGameItemProbeOrientationV1 {
    uint32_t flags,reserved;
    double minimum_normal_offset_m,maximum_normal_alignment;
} PoimaGameItemProbeOrientationV1;
typedef struct PoimaGameItemOrientedPickupV12 {
    PoimaGameItemAttachmentCommandV3 sampled;
    const PoimaGameItemProbeOrientationV1* orientation;
} PoimaGameItemOrientedPickupV12;
/* attachment_get version 6 reads an oriented surface refusal. kind is
 * Absent0, MinimumOffset1 or MaximumAlignment2. value_present is zero
 * when the required normal was unavailable. */
typedef struct PoimaGameItemOrientationMissV6 {
    uint32_t version,bytes,kind,value_present;
    PoimaEntityId item,anchor;
    uint64_t sampled_tick;
    double value,limit;
} PoimaGameItemOrientationMissV6;
/* attachment_get version 5 returns a blocked pickup witness, with segment
 * zero when there was no such result at the callback-entry tick. */
typedef struct PoimaGameItemPickupBlockerV5 {
    uint32_t version,bytes,segment,interval;
    PoimaEntityId item,anchor,obstacle;
    uint64_t sampled_tick;
    double fraction,penetration_m;
} PoimaGameItemPickupBlockerV5;
/* item_attachment_recovery_v1 accepts the same command layout at version 4.
 * attachment_get accepts version 2 for receipt readback from the input tick.
 * status is Absent0, Transferred1, FrameMiss2 or SurfaceMiss3. */
typedef struct PoimaGameItemAttachmentOutcomeV2 {
    uint32_t version,bytes,status,probe_index;
    PoimaEntityId entity,anchor;
    uint64_t sampled_tick,target_triangle;
    double position_error_m,position_limit_m,rotation_error_deg,rotation_limit_deg,distance_m,distance_limit_m;
    uint32_t rotation_available,reserved;
} PoimaGameItemAttachmentOutcomeV2;
/* item_attachment_pickup_v1 uses PoimaGameItemAttachmentCommandV3 at
 * version 6 with mode KeepWorld0. A successful sampled transfer retires the
 * item's active release body. Read the result with the version-2 outcome. */
/* item_attachment_release_v1 uses attachment_set version 5 and
 * attachment_get version 3. The collision result is sampled on the
 * committed tick. Status: Absent0, Released1, Blocked2. The anchor is the
 * new body on success or the unchanged holder on obstruction. */
typedef struct PoimaGameItemReleaseCommandV5 {
    uint32_t version,bytes;
    PoimaEntityId item,body_template;
    uint32_t reserved,reserved_tail;
    double body_position[3],body_rotation[4],linear_velocity_m_s[3],angular_velocity_rad_s[3];
} PoimaGameItemReleaseCommandV5;
typedef struct PoimaGameItemReleaseOutcomeV3 {
    uint32_t version,bytes,status,reserved;
    PoimaEntityId item,anchor,obstacle;
    uint64_t sampled_tick;
    double penetration_m;
} PoimaGameItemReleaseOutcomeV3;
/* item_attachment_aim_v1 uses attachment_get version 4 with a null entity.
 * ray is borrowed input; it is zeroed on output. A zero item indicates
 * no released item, including a hit on any other physical collider. */
typedef struct PoimaGameReleasedItemAimV4 {
    uint32_t version,bytes,triangle_present,triangle;
    PoimaGameRay ray;
    PoimaGameHit hit;
    PoimaEntityId item;
    uint64_t sampled_tick,structure_revision;
} PoimaGameReleasedItemAimV4;
typedef struct PoimaGameItemAttachmentServicesV1 {
    PoimaGamePhysicalRecoveryServicesV1 recovery;
    int32_t (POIMA_CALL *attachment_get)(void*,const PoimaEntityId*,PoimaGameItemAttachmentStateV1*,PoimaGameError*);
    int32_t (POIMA_CALL *attachment_set)(void*,const PoimaGameItemAttachmentCommandV1*,PoimaGameError*);
} PoimaGameItemAttachmentServicesV1;

/* Tick-only burst staged on an authored particle emitter. The emitter is an
 * entity ID, including a template node created in the current Tick. */
typedef struct PoimaGameParticleBurstV1 {
    uint32_t version,bytes;
    PoimaEntityId emitter;
    uint32_t count,reserved;
} PoimaGameParticleBurstV1;
typedef struct PoimaGameParticleServicesV1 {
    PoimaGameItemAttachmentServicesV1 attachments;
    int32_t (POIMA_CALL *particle_burst)(void*,const PoimaGameParticleBurstV1*,PoimaGameError*);
} PoimaGameParticleServicesV1;

/* Tick-only persistent surface mark. The ray must first hit receiver.
 * With a nonzero source, the ray is local to the source's final rigid pose.
 * A zero source selects a world-space ray. The host copies this command. */
typedef struct PoimaGameSurfaceMarkCommandV1 {
    uint32_t version,bytes;
    PoimaEntityId receiver,source;
    double origin[3],direction[3],distance;
    float half_extent_m[2],half_depth_m,minimum_normal_dot,edge_fraction,linear_rgb[3],opacity,roughness;
} PoimaGameSurfaceMarkCommandV1;
typedef struct PoimaGameSurfaceMarkServicesV1 {
    PoimaGameParticleServicesV1 particles;
    int32_t (POIMA_CALL *surface_mark)(void*,const PoimaGameSurfaceMarkCommandV1*,PoimaGameError*);
} PoimaGameSurfaceMarkServicesV1;

/* surface_mark_direction_v2 extends placement with a travel vector in the
 * same frame as the ray. The header uses version 2 and the V2 byte count. */
typedef struct PoimaGameSurfaceMarkCommandV2 {
    PoimaGameSurfaceMarkCommandV1 mark;
    double travel_direction[3];
} PoimaGameSurfaceMarkCommandV2;
typedef struct PoimaGameSurfaceMarkDirectionServicesV2 {
    PoimaGameSurfaceMarkServicesV1 marks;
    int32_t (POIMA_CALL *surface_mark_direction)(void*,const PoimaGameSurfaceMarkCommandV2*,PoimaGameError*);
} PoimaGameSurfaceMarkDirectionServicesV2;

/* surface_mark_texture_v3 selects a nonzero profile ID in the frozen world
 * catalog. With a required travel direction, the profile follows the saved
 * mark axes. The nested command header uses version 3 and the V3 byte count. */
typedef struct PoimaGameSurfaceMarkCommandV3 {
    PoimaGameSurfaceMarkCommandV2 directional;
    PoimaEntityId profile;
} PoimaGameSurfaceMarkCommandV3;
typedef struct PoimaGameSurfaceMarkTextureServicesV3 {
    PoimaGameSurfaceMarkDirectionServicesV2 directional;
    int32_t (POIMA_CALL *surface_mark_texture)(void*,const PoimaGameSurfaceMarkCommandV3*,PoimaGameError*);
} PoimaGameSurfaceMarkTextureServicesV3;

/* surface_mark_timed_v4 has a 1..216000 tick lifetime. A zero profile
 * selects analytic coverage. Overflow 0 rejects a full receiver or scene.
 * Overflow 1 recycles the oldest eligible timed mark, or skips placement if
 * none is eligible. The nested command header uses version 4 and the V4 size. */
typedef struct PoimaGameSurfaceMarkCommandV4 {
    PoimaGameSurfaceMarkCommandV3 textured;
    uint32_t lifetime_ticks,overflow;
} PoimaGameSurfaceMarkCommandV4;
typedef struct PoimaGameSurfaceMarkTimedServicesV4 {
    PoimaGameSurfaceMarkTextureServicesV3 textured;
    int32_t (POIMA_CALL *surface_mark_timed)(void*,const PoimaGameSurfaceMarkCommandV4*,PoimaGameError*);
} PoimaGameSurfaceMarkTimedServicesV4;

/* surface_wetness_v1 consumes 1..64 consecutive game-clock seconds after
 * physics in the current tick. Rain depths are integer nanometres, one per
 * second. The input buffer is borrowed only for the duration of the call. */
typedef struct PoimaGameWetnessServicesV1 {
    PoimaGameSurfaceMarkTimedServicesV4 timed;
    int32_t (POIMA_CALL *wetness_advance)(void* context,uint64_t first_quantum,
        const uint32_t* rain_nm,uint32_t count,PoimaGameError* error);
} PoimaGameWetnessServicesV1;

/* solar_lighting_v1 stages one complete game-clock sample during Tick. The unit
 * vector points toward the sun. The record is borrowed only during the call. */
typedef struct PoimaGameSolarLightingV1 {
    uint32_t version,bytes;
    uint64_t world_milliseconds;
    double toward_sun[3];
    float sun_gain,sun_tint[3],sky_gain,ambient[3];
} PoimaGameSolarLightingV1;
typedef struct PoimaGameSolarLightingServicesV1 {
    PoimaGameWetnessServicesV1 wetness;
    int32_t (POIMA_CALL *solar_lighting_set)(void*,const PoimaGameSolarLightingV1*,PoimaGameError*);
} PoimaGameSolarLightingServicesV1;

/* Tick-only reservoir exchange inside the active water region. IDs use the
 * authored storage name grammar. Transfers in one Tick are ordered. */
typedef struct PoimaGameReservoirContentsV1 {
    double volume_m3, capacity_m3;
} PoimaGameReservoirContentsV1;
typedef struct PoimaGameReservoirExchangeServicesV1 {
    PoimaGameSolarLightingServicesV1 solar;
    int32_t (POIMA_CALL *reservoir_contents)(void*,const char*,uint32_t,PoimaGameReservoirContentsV1*,PoimaGameError*);
    int32_t (POIMA_CALL *reservoir_exchange)(void*,const char*,uint32_t,const char*,uint32_t,double,double*,PoimaGameError*);
} PoimaGameReservoirExchangeServicesV1;
typedef struct PoimaGameWeatherWindServicesV1 {
    PoimaGameReservoirExchangeServicesV1 reservoir;
    int32_t (POIMA_CALL *weather_wind_set)(void*,double,double,PoimaGameError*);
} PoimaGameWeatherWindServicesV1;

/* Tick-only committed water point read. Flags: bit 0 region active, bit 1
 * submerged finite-grid current available. Kind: 0 none, 1 grid, 2 offshore,
 * 3 placed reservoir. Column fields are zero with no column. */
typedef struct PoimaGameWaterSampleRequestV1 {
    uint32_t version, bytes;
    double point_m[3];
} PoimaGameWaterSampleRequestV1;
typedef struct PoimaGameWaterSampleResultV1 {
    uint32_t version, bytes, flags, kind;
    double floor_m, surface_m, depth_m, submersion_m;
    double normal[3], current_m_s[3];
} PoimaGameWaterSampleResultV1;
typedef struct PoimaGameWaterSampleServicesV1 {
    PoimaGameWeatherWindServicesV1 wind;
    int32_t (POIMA_CALL *water_sample)(void*,const PoimaGameWaterSampleRequestV1*,PoimaGameWaterSampleResultV1*,PoimaGameError*);
} PoimaGameWaterSampleServicesV1;

typedef struct PoimaGameCall {
    uint32_t version,operation; uint64_t handle;
    const char* text; void* state; uint32_t state_bytes,input_count;
    const PoimaGameServices* services; const PoimaGameInput* inputs; uint64_t tick;
    char* output; uint32_t output_capacity,reserved;
} PoimaGameCall;
#ifdef __cplusplus
static_assert(sizeof(PoimaGameItemReleaseCommandV5)==152 && alignof(PoimaGameItemReleaseCommandV5)==8 &&
    offsetof(PoimaGameItemReleaseCommandV5,item)==8 && offsetof(PoimaGameItemReleaseCommandV5,body_template)==24 &&
    offsetof(PoimaGameItemReleaseCommandV5,body_position)==48 && offsetof(PoimaGameItemReleaseCommandV5,body_rotation)==72 &&
    offsetof(PoimaGameItemReleaseCommandV5,linear_velocity_m_s)==104 && offsetof(PoimaGameItemReleaseCommandV5,angular_velocity_rad_s)==128);
static_assert(sizeof(PoimaGameItemReleaseOutcomeV3)==80 && alignof(PoimaGameItemReleaseOutcomeV3)==8 &&
    offsetof(PoimaGameItemReleaseOutcomeV3,item)==16 && offsetof(PoimaGameItemReleaseOutcomeV3,anchor)==32 &&
    offsetof(PoimaGameItemReleaseOutcomeV3,obstacle)==48 && offsetof(PoimaGameItemReleaseOutcomeV3,sampled_tick)==64 &&
    offsetof(PoimaGameItemReleaseOutcomeV3,penetration_m)==72);
static_assert(sizeof(PoimaGameItemAttachmentOutcomeV2)==120 && alignof(PoimaGameItemAttachmentOutcomeV2)==8 &&
    offsetof(PoimaGameItemAttachmentOutcomeV2,entity)==16 && offsetof(PoimaGameItemAttachmentOutcomeV2,anchor)==32 &&
    offsetof(PoimaGameItemAttachmentOutcomeV2,sampled_tick)==48 && offsetof(PoimaGameItemAttachmentOutcomeV2,target_triangle)==56 &&
    offsetof(PoimaGameItemAttachmentOutcomeV2,position_error_m)==64 && offsetof(PoimaGameItemAttachmentOutcomeV2,distance_m)==96 &&
    offsetof(PoimaGameItemAttachmentOutcomeV2,rotation_available)==112);
static_assert(sizeof(PoimaGameItemSurfaceProbeV1)==88 && alignof(PoimaGameItemSurfaceProbeV1)==8 &&
    offsetof(PoimaGameItemSurfaceProbeV1,target)==16 && offsetof(PoimaGameItemSurfaceProbeV1,source_index)==32 &&
    offsetof(PoimaGameItemSurfaceProbeV1,target_count)==40 && offsetof(PoimaGameItemSurfaceProbeV1,barycentric)==48 &&
    offsetof(PoimaGameItemSurfaceProbeV1,distance_limit_m)==72 && offsetof(PoimaGameItemSurfaceProbeV1,target_triangles)==80);
static_assert(sizeof(PoimaGameItemProbeOrientationV1)==24 &&
    offsetof(PoimaGameItemProbeOrientationV1,minimum_normal_offset_m)==8);
static_assert(sizeof(PoimaGameItemOrientedPickupV12)==280 &&
    offsetof(PoimaGameItemOrientedPickupV12,sampled)==0 && offsetof(PoimaGameItemOrientedPickupV12,orientation)==272);
static_assert(sizeof(PoimaGameItemOrientationMissV6)==72 &&
    offsetof(PoimaGameItemOrientationMissV6,item)==16 && offsetof(PoimaGameItemOrientationMissV6,sampled_tick)==48 &&
    offsetof(PoimaGameItemOrientationMissV6,value)==56 && offsetof(PoimaGameItemOrientationMissV6,limit)==64);
static_assert(sizeof(PoimaGameItemAttachmentCommandV3)==272 && alignof(PoimaGameItemAttachmentCommandV3)==8 &&
    offsetof(PoimaGameItemAttachmentCommandV3,contact)==0 && offsetof(PoimaGameItemAttachmentCommandV3,probes)==256 &&
    offsetof(PoimaGameItemAttachmentCommandV3,probe_count)==264 && offsetof(PoimaGameItemAttachmentCommandV3,reserved)==268);
static_assert(sizeof(PoimaGameItemPickupClearanceV7)==312 && alignof(PoimaGameItemPickupClearanceV7)==8 &&
    offsetof(PoimaGameItemPickupClearanceV7,rig)==272 && offsetof(PoimaGameItemPickupClearanceV7,radii)==288 &&
    offsetof(PoimaGameItemPickupClearanceV7,slot)==304);
static_assert(sizeof(PoimaGameItemPickupBlockerV5)==88 && alignof(PoimaGameItemPickupBlockerV5)==8 &&
    offsetof(PoimaGameItemPickupBlockerV5,item)==16 && offsetof(PoimaGameItemPickupBlockerV5,obstacle)==48 &&
    offsetof(PoimaGameItemPickupBlockerV5,sampled_tick)==64 && offsetof(PoimaGameItemPickupBlockerV5,penetration_m)==80);
static_assert(sizeof(PoimaGameItemAttachmentStateV1)==64 && alignof(PoimaGameItemAttachmentStateV1)==8 &&
    offsetof(PoimaGameItemAttachmentStateV1,entity)==16 && offsetof(PoimaGameItemAttachmentStateV1,anchor)==32 &&
    offsetof(PoimaGameItemAttachmentStateV1,sampled_tick)==48 && offsetof(PoimaGameItemAttachmentStateV1,structure_revision)==56);
static_assert(sizeof(PoimaGameItemAttachmentCommandV1)==128 && alignof(PoimaGameItemAttachmentCommandV1)==8 &&
    offsetof(PoimaGameItemAttachmentCommandV1,entity)==8 && offsetof(PoimaGameItemAttachmentCommandV1,anchor)==24 &&
    offsetof(PoimaGameItemAttachmentCommandV1,mode)==40 && offsetof(PoimaGameItemAttachmentCommandV1,position)==48 &&
    offsetof(PoimaGameItemAttachmentCommandV1,rotation)==72 && offsetof(PoimaGameItemAttachmentCommandV1,scale)==104);
static_assert(sizeof(PoimaGameItemAttachmentCommandV2)==256 && alignof(PoimaGameItemAttachmentCommandV2)==8 &&
    offsetof(PoimaGameItemAttachmentCommandV2,command)==0 && offsetof(PoimaGameItemAttachmentCommandV2,item_position)==128 &&
    offsetof(PoimaGameItemAttachmentCommandV2,item_rotation)==152 && offsetof(PoimaGameItemAttachmentCommandV2,anchor_position)==184 &&
    offsetof(PoimaGameItemAttachmentCommandV2,anchor_rotation)==208 && offsetof(PoimaGameItemAttachmentCommandV2,position_limit_m)==240 &&
    offsetof(PoimaGameItemAttachmentCommandV2,rotation_limit_deg)==248);
static_assert(sizeof(PoimaGameItemAttachmentServicesV1)==528 && alignof(PoimaGameItemAttachmentServicesV1)==8 &&
    offsetof(PoimaGameItemAttachmentServicesV1,recovery)==0 && offsetof(PoimaGameItemAttachmentServicesV1,attachment_get)==512 &&
    offsetof(PoimaGameItemAttachmentServicesV1,attachment_set)==520);
static_assert(sizeof(PoimaGameParticleBurstV1)==32 && alignof(PoimaGameParticleBurstV1)==8 &&
    offsetof(PoimaGameParticleBurstV1,emitter)==8 && offsetof(PoimaGameParticleBurstV1,count)==24 &&
    offsetof(PoimaGameParticleBurstV1,reserved)==28);
static_assert(sizeof(PoimaGameParticleServicesV1)==536 && alignof(PoimaGameParticleServicesV1)==8 &&
    offsetof(PoimaGameParticleServicesV1,attachments)==0 && offsetof(PoimaGameParticleServicesV1,particle_burst)==528);
static_assert(sizeof(PoimaGameSurfaceMarkCommandV1)==136 && alignof(PoimaGameSurfaceMarkCommandV1)==8 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,version)==0 && offsetof(PoimaGameSurfaceMarkCommandV1,bytes)==4 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,receiver)==8 && offsetof(PoimaGameSurfaceMarkCommandV1,source)==24 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,origin)==40 && offsetof(PoimaGameSurfaceMarkCommandV1,direction)==64 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,distance)==88 && offsetof(PoimaGameSurfaceMarkCommandV1,half_extent_m)==96 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,half_depth_m)==104 && offsetof(PoimaGameSurfaceMarkCommandV1,minimum_normal_dot)==108 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,edge_fraction)==112 && offsetof(PoimaGameSurfaceMarkCommandV1,linear_rgb)==116 &&
    offsetof(PoimaGameSurfaceMarkCommandV1,opacity)==128 && offsetof(PoimaGameSurfaceMarkCommandV1,roughness)==132);
static_assert(sizeof(PoimaGameSurfaceMarkServicesV1)==544 && alignof(PoimaGameSurfaceMarkServicesV1)==8 &&
    offsetof(PoimaGameSurfaceMarkServicesV1,particles)==0 && offsetof(PoimaGameSurfaceMarkServicesV1,surface_mark)==536);
static_assert(sizeof(PoimaGameSurfaceMarkCommandV2)==160 && alignof(PoimaGameSurfaceMarkCommandV2)==8 &&
    offsetof(PoimaGameSurfaceMarkCommandV2,mark)==0 && offsetof(PoimaGameSurfaceMarkCommandV2,travel_direction)==136);
static_assert(sizeof(PoimaGameSurfaceMarkDirectionServicesV2)==552 && alignof(PoimaGameSurfaceMarkDirectionServicesV2)==8 &&
    offsetof(PoimaGameSurfaceMarkDirectionServicesV2,marks)==0 &&
    offsetof(PoimaGameSurfaceMarkDirectionServicesV2,surface_mark_direction)==544);
static_assert(sizeof(PoimaGameSurfaceMarkCommandV3)==176 && alignof(PoimaGameSurfaceMarkCommandV3)==8 &&
    offsetof(PoimaGameSurfaceMarkCommandV3,directional)==0 && offsetof(PoimaGameSurfaceMarkCommandV3,profile)==160);
static_assert(sizeof(PoimaGameSurfaceMarkTextureServicesV3)==560 && alignof(PoimaGameSurfaceMarkTextureServicesV3)==8 &&
    offsetof(PoimaGameSurfaceMarkTextureServicesV3,directional)==0 &&
    offsetof(PoimaGameSurfaceMarkTextureServicesV3,surface_mark_texture)==552);
static_assert(sizeof(PoimaGameSurfaceMarkCommandV4)==184 && alignof(PoimaGameSurfaceMarkCommandV4)==8 &&
    offsetof(PoimaGameSurfaceMarkCommandV4,textured)==0 && offsetof(PoimaGameSurfaceMarkCommandV4,lifetime_ticks)==176 &&
    offsetof(PoimaGameSurfaceMarkCommandV4,overflow)==180);
static_assert(sizeof(PoimaGameSurfaceMarkTimedServicesV4)==568 && alignof(PoimaGameSurfaceMarkTimedServicesV4)==8 &&
    offsetof(PoimaGameSurfaceMarkTimedServicesV4,textured)==0 &&
    offsetof(PoimaGameSurfaceMarkTimedServicesV4,surface_mark_timed)==560);
static_assert(sizeof(PoimaGameWetnessServicesV1)==576 && alignof(PoimaGameWetnessServicesV1)==8 &&
    offsetof(PoimaGameWetnessServicesV1,timed)==0 &&
    offsetof(PoimaGameWetnessServicesV1,wetness_advance)==568);
static_assert(sizeof(PoimaGameSolarLightingV1)==72 && alignof(PoimaGameSolarLightingV1)==8 &&
    offsetof(PoimaGameSolarLightingV1,world_milliseconds)==8 && offsetof(PoimaGameSolarLightingV1,toward_sun)==16 &&
    offsetof(PoimaGameSolarLightingV1,sun_gain)==40 && offsetof(PoimaGameSolarLightingV1,sun_tint)==44 &&
    offsetof(PoimaGameSolarLightingV1,sky_gain)==56 && offsetof(PoimaGameSolarLightingV1,ambient)==60);
static_assert(sizeof(PoimaGameSolarLightingServicesV1)==584 && alignof(PoimaGameSolarLightingServicesV1)==8 &&
    offsetof(PoimaGameSolarLightingServicesV1,wetness)==0 && offsetof(PoimaGameSolarLightingServicesV1,solar_lighting_set)==576);
static_assert(sizeof(PoimaGameReservoirContentsV1)==16 && alignof(PoimaGameReservoirContentsV1)==8 &&
    offsetof(PoimaGameReservoirContentsV1,capacity_m3)==8);
static_assert(sizeof(PoimaGameReservoirExchangeServicesV1)==600 && alignof(PoimaGameReservoirExchangeServicesV1)==8 &&
    offsetof(PoimaGameReservoirExchangeServicesV1,solar)==0 &&
    offsetof(PoimaGameReservoirExchangeServicesV1,reservoir_contents)==584 &&
    offsetof(PoimaGameReservoirExchangeServicesV1,reservoir_exchange)==592);
static_assert(sizeof(PoimaGameWeatherWindServicesV1)==608 && alignof(PoimaGameWeatherWindServicesV1)==8 &&
    offsetof(PoimaGameWeatherWindServicesV1,reservoir)==0 &&
    offsetof(PoimaGameWeatherWindServicesV1,weather_wind_set)==600);
static_assert(sizeof(PoimaGameWaterSampleRequestV1)==32 && alignof(PoimaGameWaterSampleRequestV1)==8 &&
    offsetof(PoimaGameWaterSampleRequestV1,point_m)==8);
static_assert(sizeof(PoimaGameWaterSampleResultV1)==96 && alignof(PoimaGameWaterSampleResultV1)==8 &&
    offsetof(PoimaGameWaterSampleResultV1,flags)==8 && offsetof(PoimaGameWaterSampleResultV1,kind)==12 &&
    offsetof(PoimaGameWaterSampleResultV1,floor_m)==16 && offsetof(PoimaGameWaterSampleResultV1,normal)==48 &&
    offsetof(PoimaGameWaterSampleResultV1,current_m_s)==72);
static_assert(sizeof(PoimaGameWaterSampleServicesV1)==616 && alignof(PoimaGameWaterSampleServicesV1)==8 &&
    offsetof(PoimaGameWaterSampleServicesV1,wind)==0 && offsetof(PoimaGameWaterSampleServicesV1,water_sample)==608);
static_assert(sizeof(PoimaGameReleasedItemAimV4)==208 && alignof(PoimaGameReleasedItemAimV4)==8 &&
    offsetof(PoimaGameReleasedItemAimV4,ray)==16 && offsetof(PoimaGameReleasedItemAimV4,hit)==88 &&
    offsetof(PoimaGameReleasedItemAimV4,item)==176 && offsetof(PoimaGameReleasedItemAimV4,sampled_tick)==192 &&
    offsetof(PoimaGameReleasedItemAimV4,structure_revision)==200);
static_assert(sizeof(PoimaGamePhysicalRecoveryServicesV1)==512 && alignof(PoimaGamePhysicalRecoveryServicesV1)==8 && offsetof(PoimaGamePhysicalRecoveryServicesV1,animation)==0 && offsetof(PoimaGamePhysicalRecoveryServicesV1,physical_recovery_get)==496 && offsetof(PoimaGamePhysicalRecoveryServicesV1,physical_recovery_request)==504);
static_assert(sizeof(PoimaGamePhysicalRecoveryStateV1)==144 && alignof(PoimaGamePhysicalRecoveryStateV1)==8 && offsetof(PoimaGamePhysicalRecoveryStateV1,entity)==16 && offsetof(PoimaGamePhysicalRecoveryStateV1,sampled_tick)==32 && offsetof(PoimaGamePhysicalRecoveryStateV1,generation)==40 && offsetof(PoimaGamePhysicalRecoveryStateV1,assessment_revision)==48 && offsetof(PoimaGamePhysicalRecoveryStateV1,flags)==56 && offsetof(PoimaGamePhysicalRecoveryStateV1,stable_ticks)==60 && offsetof(PoimaGamePhysicalRecoveryStateV1,required_stable_ticks)==64 && offsetof(PoimaGamePhysicalRecoveryStateV1,last_attempt_result)==68 && offsetof(PoimaGamePhysicalRecoveryStateV1,last_attempt_tick)==72 && offsetof(PoimaGamePhysicalRecoveryStateV1,returned_tick)==80 && offsetof(PoimaGamePhysicalRecoveryStateV1,maximum_linear_speed)==88 && offsetof(PoimaGamePhysicalRecoveryStateV1,maximum_angular_speed)==96 && offsetof(PoimaGamePhysicalRecoveryStateV1,minimum_upright_dot)==104 && offsetof(PoimaGamePhysicalRecoveryStateV1,wrapper_distance)==112 && offsetof(PoimaGamePhysicalRecoveryStateV1,wrapper_angle)==120 && offsetof(PoimaGamePhysicalRecoveryStateV1,support_bodies)==128 && offsetof(PoimaGamePhysicalRecoveryStateV1,support_mask)==136 && offsetof(PoimaGamePhysicalRecoveryStateV1,reserved)==140);
static_assert(sizeof(PoimaGamePhysicalRecoveryCommandV1)==32 && alignof(PoimaGamePhysicalRecoveryCommandV1)==8 && offsetof(PoimaGamePhysicalRecoveryCommandV1,entity)==8 && offsetof(PoimaGamePhysicalRecoveryCommandV1,reserved)==24);
static_assert(sizeof(PoimaGamePhysicalRigAnimationServicesV1)==496 && alignof(PoimaGamePhysicalRigAnimationServicesV1)==8 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,drive)==0 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_animation_get)==448 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_animation_layer_get)==456 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_animation_set)==464 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_animation_rate_set)==472 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_drive_source_get)==480 && offsetof(PoimaGamePhysicalRigAnimationServicesV1,physical_rig_drive_source_set)==488);
static_assert(sizeof(PoimaGamePhysicalRigDriveSourceStateV1)==208 && alignof(PoimaGamePhysicalRigDriveSourceStateV1)==8 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,version)==0 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,bytes)==4 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,present)==8 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,flags)==12 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,entity)==16 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,joint_bytes)==32 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,reserved_name)==36 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,joint)==40 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,source)==104 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,limit_policy)==108 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,sampled_tick)==112 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,requested_rotation)==120 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,target_rotation)==152 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,correction_radians)==184 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,chart_condition)==192 && offsetof(PoimaGamePhysicalRigDriveSourceStateV1,reserved_tail)==200);
static_assert(sizeof(PoimaGamePhysicalRigDriveSourceCommandV1)==56 && alignof(PoimaGamePhysicalRigDriveSourceCommandV1)==8 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,version)==0 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,bytes)==4 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,entity)==8 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,joint)==24 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,joint_bytes)==32 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,reserved)==36 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,source)==40 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,reserved_source)==44 && offsetof(PoimaGamePhysicalRigDriveSourceCommandV1,strength)==48);
static_assert(sizeof(PoimaGamePhysicalRigDriveServicesV1)==448 && alignof(PoimaGamePhysicalRigDriveServicesV1)==8 && offsetof(PoimaGamePhysicalRigDriveServicesV1,physical)==0 && offsetof(PoimaGamePhysicalRigDriveServicesV1,physical_rig_summary_v2)==424 && offsetof(PoimaGamePhysicalRigDriveServicesV1,physical_rig_drive_get)==432 && offsetof(PoimaGamePhysicalRigDriveServicesV1,physical_rig_drive_set)==440);
static_assert(sizeof(PoimaGamePhysicalRigDriveRequestV1)==40 && offsetof(PoimaGamePhysicalRigDriveRequestV1,entity)==8 && offsetof(PoimaGamePhysicalRigDriveRequestV1,joint)==24 && offsetof(PoimaGamePhysicalRigDriveRequestV1,joint_bytes)==32 && offsetof(PoimaGamePhysicalRigDriveRequestV1,reserved)==36);
static_assert(sizeof(PoimaGamePhysicalRigDriveStateV1)==168 && offsetof(PoimaGamePhysicalRigDriveStateV1,entity)==16 && offsetof(PoimaGamePhysicalRigDriveStateV1,joint_bytes)==32 && offsetof(PoimaGamePhysicalRigDriveStateV1,reserved_name)==36 && offsetof(PoimaGamePhysicalRigDriveStateV1,joint)==40 && offsetof(PoimaGamePhysicalRigDriveStateV1,target_rotation)==104 && offsetof(PoimaGamePhysicalRigDriveStateV1,strength)==136 && offsetof(PoimaGamePhysicalRigDriveStateV1,stiffness)==144 && offsetof(PoimaGamePhysicalRigDriveStateV1,damping)==152 && offsetof(PoimaGamePhysicalRigDriveStateV1,max_torque)==160);
static_assert(sizeof(PoimaGamePhysicalRigDriveCommandV1)==80 && offsetof(PoimaGamePhysicalRigDriveCommandV1,entity)==8 && offsetof(PoimaGamePhysicalRigDriveCommandV1,joint)==24 && offsetof(PoimaGamePhysicalRigDriveCommandV1,joint_bytes)==32 && offsetof(PoimaGamePhysicalRigDriveCommandV1,reserved)==36 && offsetof(PoimaGamePhysicalRigDriveCommandV1,target_rotation)==40 && offsetof(PoimaGamePhysicalRigDriveCommandV1,strength)==72);
static_assert(sizeof(PoimaGamePhysicalRigServicesV1)==424 && alignof(PoimaGamePhysicalRigServicesV1)==8 && offsetof(PoimaGamePhysicalRigServicesV1,capsule)==0 && offsetof(PoimaGamePhysicalRigServicesV1,physical_rig_summary)==400 && offsetof(PoimaGamePhysicalRigServicesV1,physical_rig_part)==408 && offsetof(PoimaGamePhysicalRigServicesV1,physical_rig_command)==416);
static_assert(sizeof(PoimaGamePhysicalRigSummaryV1)==48 && offsetof(PoimaGamePhysicalRigSummaryV1,entity)==16 && offsetof(PoimaGamePhysicalRigSummaryV1,body_count)==32 && offsetof(PoimaGamePhysicalRigSummaryV1,reserved)==40);
static_assert(sizeof(PoimaGamePhysicalRigPartRequestV1)==40 && offsetof(PoimaGamePhysicalRigPartRequestV1,entity)==8 && offsetof(PoimaGamePhysicalRigPartRequestV1,part)==24 && offsetof(PoimaGamePhysicalRigPartRequestV1,part_bytes)==32 && offsetof(PoimaGamePhysicalRigPartRequestV1,reserved)==36);
static_assert(sizeof(PoimaGamePhysicalRigPartStateV1)==368 && offsetof(PoimaGamePhysicalRigPartStateV1,entity)==16 && offsetof(PoimaGamePhysicalRigPartStateV1,node_entity)==32 && offsetof(PoimaGamePhysicalRigPartStateV1,node)==48 && offsetof(PoimaGamePhysicalRigPartStateV1,body_id)==52 && offsetof(PoimaGamePhysicalRigPartStateV1,part_bytes)==56 && offsetof(PoimaGamePhysicalRigPartStateV1,reserved)==60 && offsetof(PoimaGamePhysicalRigPartStateV1,part)==64 && offsetof(PoimaGamePhysicalRigPartStateV1,position)==128 && offsetof(PoimaGamePhysicalRigPartStateV1,rotation)==152 && offsetof(PoimaGamePhysicalRigPartStateV1,linear_velocity)==184 && offsetof(PoimaGamePhysicalRigPartStateV1,angular_velocity)==208 && offsetof(PoimaGamePhysicalRigPartStateV1,mass)==232 && offsetof(PoimaGamePhysicalRigPartStateV1,inertia)==240 && offsetof(PoimaGamePhysicalRigPartStateV1,max_linear_velocity)==312 && offsetof(PoimaGamePhysicalRigPartStateV1,restitution)==352 && offsetof(PoimaGamePhysicalRigPartStateV1,reserved_tail)==360);
static_assert(sizeof(PoimaGamePhysicalRigCommandV1)==96 && offsetof(PoimaGamePhysicalRigCommandV1,entity)==8 && offsetof(PoimaGamePhysicalRigCommandV1,flags)==24 && offsetof(PoimaGamePhysicalRigCommandV1,reserved)==28 && offsetof(PoimaGamePhysicalRigCommandV1,part)==32 && offsetof(PoimaGamePhysicalRigCommandV1,part_bytes)==40 && offsetof(PoimaGamePhysicalRigCommandV1,reserved_name)==44 && offsetof(PoimaGamePhysicalRigCommandV1,world_point)==48 && offsetof(PoimaGamePhysicalRigCommandV1,impulse)==72);
static_assert(sizeof(PoimaGameCameraPoseV1)==56 && alignof(PoimaGameCameraPoseV1)==8 && offsetof(PoimaGameCameraPoseV1,rotation)==24);
static_assert(sizeof(PoimaGameCameraPoseCommandV1)==144 && offsetof(PoimaGameCameraPoseCommandV1,entity)==8 && offsetof(PoimaGameCameraPoseCommandV1,channels)==24 && offsetof(PoimaGameCameraPoseCommandV1,reserved)==28 && offsetof(PoimaGameCameraPoseCommandV1,world)==32 && offsetof(PoimaGameCameraPoseCommandV1,viewmodel)==88);
static_assert(sizeof(PoimaGameCameraPoseStateV1)==272 && offsetof(PoimaGameCameraPoseStateV1,present)==8 && offsetof(PoimaGameCameraPoseStateV1,flags)==12 && offsetof(PoimaGameCameraPoseStateV1,entity)==16 && offsetof(PoimaGameCameraPoseStateV1,world)==32 && offsetof(PoimaGameCameraPoseStateV1,viewmodel)==88 && offsetof(PoimaGameCameraPoseStateV1,base_world)==144);
static_assert(sizeof(PoimaGameCameraPoseServicesV1)==392 && offsetof(PoimaGameCameraPoseServicesV1,animation_rate)==0 && offsetof(PoimaGameCameraPoseServicesV1,camera_pose_get)==376 && offsetof(PoimaGameCameraPoseServicesV1,camera_pose_set)==384);
static_assert(sizeof(PoimaGameCapsuleCastRequestV1)==128 && alignof(PoimaGameCapsuleCastRequestV1)==8 && offsetof(PoimaGameCapsuleCastRequestV1,position)==8 && offsetof(PoimaGameCapsuleCastRequestV1,rotation)==32 && offsetof(PoimaGameCapsuleCastRequestV1,radius)==64 && offsetof(PoimaGameCapsuleCastRequestV1,half_height)==72 && offsetof(PoimaGameCapsuleCastRequestV1,direction)==80 && offsetof(PoimaGameCapsuleCastRequestV1,distance)==104 && offsetof(PoimaGameCapsuleCastRequestV1,ignore)==112 && offsetof(PoimaGameCapsuleCastRequestV1,ignore_count)==120 && offsetof(PoimaGameCapsuleCastRequestV1,reserved)==124);
static_assert(sizeof(PoimaGameCapsuleCastResultV1)==144 && alignof(PoimaGameCapsuleCastResultV1)==8 && offsetof(PoimaGameCapsuleCastResultV1,present)==8 && offsetof(PoimaGameCapsuleCastResultV1,flags)==12 && offsetof(PoimaGameCapsuleCastResultV1,entity)==16 && offsetof(PoimaGameCapsuleCastResultV1,fraction)==32 && offsetof(PoimaGameCapsuleCastResultV1,distance)==40 && offsetof(PoimaGameCapsuleCastResultV1,point_on_query)==48 && offsetof(PoimaGameCapsuleCastResultV1,point_on_obstacle)==72 && offsetof(PoimaGameCapsuleCastResultV1,normal)==96 && offsetof(PoimaGameCapsuleCastResultV1,penetration_depth)==120 && offsetof(PoimaGameCapsuleCastResultV1,triangle)==128 && offsetof(PoimaGameCapsuleCastResultV1,reserved)==132 && offsetof(PoimaGameCapsuleCastResultV1,reserved_tail)==136);
static_assert(sizeof(PoimaGameCapsuleQueryServicesV1)==400 && offsetof(PoimaGameCapsuleQueryServicesV1,camera_pose)==0 && offsetof(PoimaGameCapsuleQueryServicesV1,capsule_cast)==392);
static_assert(sizeof(PoimaGameAnimationRateCommandV1)==40 && alignof(PoimaGameAnimationRateCommandV1)==8);
static_assert(offsetof(PoimaGameAnimationRateCommandV1,version)==0 && offsetof(PoimaGameAnimationRateCommandV1,bytes)==4 && offsetof(PoimaGameAnimationRateCommandV1,entity)==8 && offsetof(PoimaGameAnimationRateCommandV1,layer)==24 && offsetof(PoimaGameAnimationRateCommandV1,reserved)==28 && offsetof(PoimaGameAnimationRateCommandV1,speed)==32);
static_assert(sizeof(PoimaGameAnimationRateServicesV1)==376 && offsetof(PoimaGameAnimationRateServicesV1,grounding)==0 && offsetof(PoimaGameAnimationRateServicesV1,animation_rate_set)==368);
static_assert(sizeof(PoimaGameGroundingCommandV1)==48 && alignof(PoimaGameGroundingCommandV1)==8);
static_assert(offsetof(PoimaGameGroundingCommandV1,version)==0 && offsetof(PoimaGameGroundingCommandV1,bytes)==4 && offsetof(PoimaGameGroundingCommandV1,entity)==8 && offsetof(PoimaGameGroundingCommandV1,slot)==24 && offsetof(PoimaGameGroundingCommandV1,enabled)==28 && offsetof(PoimaGameGroundingCommandV1,weight)==32 && offsetof(PoimaGameGroundingCommandV1,reserved)==40);
static_assert(sizeof(PoimaGameGroundingStateV1)==48 && alignof(PoimaGameGroundingStateV1)==8);
static_assert(offsetof(PoimaGameGroundingStateV1,version)==0 && offsetof(PoimaGameGroundingStateV1,bytes)==4 && offsetof(PoimaGameGroundingStateV1,present)==8 && offsetof(PoimaGameGroundingStateV1,reserved)==12 && offsetof(PoimaGameGroundingStateV1,entity)==16 && offsetof(PoimaGameGroundingStateV1,slot)==32 && offsetof(PoimaGameGroundingStateV1,enabled)==36 && offsetof(PoimaGameGroundingStateV1,weight)==40);
static_assert(sizeof(PoimaGameGroundingServicesV1)==368 && offsetof(PoimaGameGroundingServicesV1,orientation)==0 && offsetof(PoimaGameGroundingServicesV1,grounding_get)==352 && offsetof(PoimaGameGroundingServicesV1,grounding_set)==360);
static_assert(sizeof(PoimaGameInputActionV1)==16 && alignof(PoimaGameInputActionV1)==4 && offsetof(PoimaGameInputActionV1,flags)==8 && offsetof(PoimaGameInputActionV1,reserved)==12);
static_assert(sizeof(PoimaGameInputActionServicesV1)==264 && offsetof(PoimaGameInputActionServicesV1,preferences)==0 && offsetof(PoimaGameInputActionServicesV1,input_action)==256);
static_assert(sizeof(PoimaGameHitRegionResultV1)==192 && alignof(PoimaGameHitRegionResultV1)==8 && offsetof(PoimaGameHitRegionResultV1,hit)==8 && offsetof(PoimaGameHitRegionResultV1,region_entity)==96);
static_assert(offsetof(PoimaGameHitRegionResultV1,region_name_bytes)==112 && offsetof(PoimaGameHitRegionResultV1,triangle_present)==116 && offsetof(PoimaGameHitRegionResultV1,triangle)==120 && offsetof(PoimaGameHitRegionResultV1,reserved)==124 && offsetof(PoimaGameHitRegionResultV1,region_name)==128);
static_assert(sizeof(PoimaGameHitRegionServicesV1)==272 && offsetof(PoimaGameHitRegionServicesV1,actions)==0 && offsetof(PoimaGameHitRegionServicesV1,hit_test)==264);
static_assert(sizeof(PoimaGameTwoBoneIkCommandV2)==144 && alignof(PoimaGameTwoBoneIkCommandV2)==8 && offsetof(PoimaGameTwoBoneIkCommandV2,point)==0);
static_assert(offsetof(PoimaGameTwoBoneIkCommandV2,end_orientation_present)==96 && offsetof(PoimaGameTwoBoneIkCommandV2,reserved_end_orientation)==100 && offsetof(PoimaGameTwoBoneIkCommandV2,end_rotation)==104 && offsetof(PoimaGameTwoBoneIkCommandV2,end_weight)==136);
static_assert(sizeof(PoimaGameTwoBoneIkStateV2)==248 && alignof(PoimaGameTwoBoneIkStateV2)==8 && offsetof(PoimaGameTwoBoneIkStateV2,point)==0);
static_assert(sizeof(PoimaGameIkClearanceV2)==288 && alignof(PoimaGameIkClearanceV2)==8 &&
    offsetof(PoimaGameIkClearanceV2,ignore)==80 && offsetof(PoimaGameIkClearanceV2,segment)==104 &&
    offsetof(PoimaGameIkClearanceV2,obstacle)==112 && offsetof(PoimaGameIkClearanceV2,candidate)==144 &&
    offsetof(PoimaGameIkClearanceV2,current)==216);
static_assert(offsetof(PoimaGameTwoBoneIkStateV2,end_orientation_present)==160 && offsetof(PoimaGameTwoBoneIkStateV2,reserved_end_orientation)==164 && offsetof(PoimaGameTwoBoneIkStateV2,end_rotation)==168 && offsetof(PoimaGameTwoBoneIkStateV2,end_weight)==200 && offsetof(PoimaGameTwoBoneIkStateV2,actual_end_rotation)==208 && offsetof(PoimaGameTwoBoneIkStateV2,end_angular_error)==240);
static_assert(sizeof(PoimaGameTwoBoneIkOrientationServicesV1)==352 && offsetof(PoimaGameTwoBoneIkOrientationServicesV1,character_stance)==0 && offsetof(PoimaGameTwoBoneIkOrientationServicesV1,ik_orientation_get)==336 && offsetof(PoimaGameTwoBoneIkOrientationServicesV1,ik_orientation_set)==344);
static_assert(sizeof(PoimaGameTwoBoneIkCommandV1)==96 && alignof(PoimaGameTwoBoneIkCommandV1)==8);
static_assert(offsetof(PoimaGameTwoBoneIkCommandV1,entity)==8 && offsetof(PoimaGameTwoBoneIkCommandV1,slot)==24 && offsetof(PoimaGameTwoBoneIkCommandV1,enabled)==28 && offsetof(PoimaGameTwoBoneIkCommandV1,space)==32 && offsetof(PoimaGameTwoBoneIkCommandV1,reserved)==36);
static_assert(offsetof(PoimaGameTwoBoneIkCommandV1,weight)==40 && offsetof(PoimaGameTwoBoneIkCommandV1,target)==48 && offsetof(PoimaGameTwoBoneIkCommandV1,pole)==72);
static_assert(sizeof(PoimaGameTwoBoneIkStateV1)==160 && alignof(PoimaGameTwoBoneIkStateV1)==8);
static_assert(offsetof(PoimaGameTwoBoneIkStateV1,present)==8 && offsetof(PoimaGameTwoBoneIkStateV1,slot)==12 && offsetof(PoimaGameTwoBoneIkStateV1,entity)==16 && offsetof(PoimaGameTwoBoneIkStateV1,root)==32 && offsetof(PoimaGameTwoBoneIkStateV1,middle)==36 && offsetof(PoimaGameTwoBoneIkStateV1,end)==40);
static_assert(offsetof(PoimaGameTwoBoneIkStateV1,enabled)==44 && offsetof(PoimaGameTwoBoneIkStateV1,space)==48 && offsetof(PoimaGameTwoBoneIkStateV1,reserved)==52 && offsetof(PoimaGameTwoBoneIkStateV1,weight)==56 && offsetof(PoimaGameTwoBoneIkStateV1,target)==64 && offsetof(PoimaGameTwoBoneIkStateV1,pole)==88);
static_assert(offsetof(PoimaGameTwoBoneIkStateV1,end_position)==112 && offsetof(PoimaGameTwoBoneIkStateV1,target_error)==136 && offsetof(PoimaGameTwoBoneIkStateV1,clamped)==144 && offsetof(PoimaGameTwoBoneIkStateV1,pole_fallback)==148 && offsetof(PoimaGameTwoBoneIkStateV1,reserved_tail)==152);
static_assert(sizeof(PoimaGameTwoBoneIkServicesV1)==288 && offsetof(PoimaGameTwoBoneIkServicesV1,regions)==0 && offsetof(PoimaGameTwoBoneIkServicesV1,ik_get)==272 && offsetof(PoimaGameTwoBoneIkServicesV1,ik_set)==280);
static_assert(sizeof(PoimaGameCharacterStanceCommandV1)==32 && offsetof(PoimaGameCharacterStanceCommandV1,entity)==8 && offsetof(PoimaGameCharacterStanceCommandV1,crouch)==24 && offsetof(PoimaGameCharacterStanceCommandV1,reserved)==28);
static_assert(sizeof(PoimaGameCharacterStanceStateV1)==64 && offsetof(PoimaGameCharacterStanceStateV1,entity)==8 && offsetof(PoimaGameCharacterStanceStateV1,present)==24 && offsetof(PoimaGameCharacterStanceStateV1,flags)==28 && offsetof(PoimaGameCharacterStanceStateV1,ground_state)==32 && offsetof(PoimaGameCharacterStanceStateV1,radius)==36 && offsetof(PoimaGameCharacterStanceStateV1,standing_height)==40 && offsetof(PoimaGameCharacterStanceStateV1,crouched_height)==44 && offsetof(PoimaGameCharacterStanceStateV1,height)==48 && offsetof(PoimaGameCharacterStanceStateV1,speed)==52 && offsetof(PoimaGameCharacterStanceStateV1,camera_drop)==56 && offsetof(PoimaGameCharacterStanceStateV1,reserved)==60);
static_assert(sizeof(PoimaGameCharacterStanceServicesV1)==336 && offsetof(PoimaGameCharacterStanceServicesV1,camera_lens)==0 && offsetof(PoimaGameCharacterStanceServicesV1,character_stance_get)==320 && offsetof(PoimaGameCharacterStanceServicesV1,character_stance_set)==328);
static_assert(sizeof(PoimaGameCameraLensV1)==24 && alignof(PoimaGameCameraLensV1)==8);
static_assert(sizeof(PoimaGameCameraLensCommandV1)==80 && offsetof(PoimaGameCameraLensCommandV1,entity)==8 && offsetof(PoimaGameCameraLensCommandV1,channels)==24 && offsetof(PoimaGameCameraLensCommandV1,reserved)==28 && offsetof(PoimaGameCameraLensCommandV1,world)==32 && offsetof(PoimaGameCameraLensCommandV1,viewmodel)==56);
static_assert(sizeof(PoimaGameCameraLensStateV1)==104 && offsetof(PoimaGameCameraLensStateV1,present)==8 && offsetof(PoimaGameCameraLensStateV1,flags)==12 && offsetof(PoimaGameCameraLensStateV1,entity)==16 && offsetof(PoimaGameCameraLensStateV1,world)==32 && offsetof(PoimaGameCameraLensStateV1,viewmodel)==56 && offsetof(PoimaGameCameraLensStateV1,authored_world)==80);
static_assert(sizeof(PoimaGameCameraLensServicesV1)==320 && offsetof(PoimaGameCameraLensServicesV1,root_motion)==0 && offsetof(PoimaGameCameraLensServicesV1,camera_lens_get)==304 && offsetof(PoimaGameCameraLensServicesV1,camera_lens_set)==312);
static_assert(sizeof(PoimaGameRootMotionCommandV1)==32 && offsetof(PoimaGameRootMotionCommandV1,entity)==8 && offsetof(PoimaGameRootMotionCommandV1,enabled)==24 && offsetof(PoimaGameRootMotionCommandV1,reserved)==28);
static_assert(sizeof(PoimaGameRootMotionStateV1)==176 && alignof(PoimaGameRootMotionStateV1)==8);
static_assert(offsetof(PoimaGameRootMotionStateV1,present)==8 && offsetof(PoimaGameRootMotionStateV1,reserved)==12 && offsetof(PoimaGameRootMotionStateV1,entity)==16 && offsetof(PoimaGameRootMotionStateV1,actor)==32);
static_assert(offsetof(PoimaGameRootMotionStateV1,node)==48 && offsetof(PoimaGameRootMotionStateV1,mode)==52 && offsetof(PoimaGameRootMotionStateV1,enabled)==56 && offsetof(PoimaGameRootMotionStateV1,yaw)==60);
static_assert(offsetof(PoimaGameRootMotionStateV1,from_tick)==64 && offsetof(PoimaGameRootMotionStateV1,to_tick)==72 && offsetof(PoimaGameRootMotionStateV1,local_delta)==80 && offsetof(PoimaGameRootMotionStateV1,yaw_delta)==104);
static_assert(offsetof(PoimaGameRootMotionStateV1,world_requested)==112 && offsetof(PoimaGameRootMotionStateV1,world_applied)==136 && offsetof(PoimaGameRootMotionStateV1,applied_yaw)==160 && offsetof(PoimaGameRootMotionStateV1,translation_error)==168);
static_assert(sizeof(PoimaGameRootMotionServicesV1)==304 && offsetof(PoimaGameRootMotionServicesV1,ik)==0 && offsetof(PoimaGameRootMotionServicesV1,root_motion_get)==288 && offsetof(PoimaGameRootMotionServicesV1,root_motion_set)==296);
static_assert(sizeof(PoimaGamePreferenceValuesV1)==56 && offsetof(PoimaGamePreferenceValuesV1,invert_x)==40 && offsetof(PoimaGamePreferenceValuesV1,frames_in_flight)==52);
static_assert(sizeof(PoimaGamePreferenceSnapshotV1)==216 && offsetof(PoimaGamePreferenceSnapshotV1,owner)==16 && offsetof(PoimaGamePreferenceSnapshotV1,revision)==32 && offsetof(PoimaGamePreferenceSnapshotV1,values)==48);
static_assert(offsetof(PoimaGamePreferenceSnapshotV1,sources)==104 && offsetof(PoimaGamePreferenceSnapshotV1,next_samples)==140 && offsetof(PoimaGamePreferenceSnapshotV1,observation_mask)==148 && offsetof(PoimaGamePreferenceSnapshotV1,reserved)==156);
static_assert(offsetof(PoimaGamePreferenceSnapshotV1,observed_revision)==160 && offsetof(PoimaGamePreferenceSnapshotV1,effective_fov)==184 && offsetof(PoimaGamePreferenceSnapshotV1,sink_gain)==208);
static_assert(sizeof(PoimaGamePreferencePatchV1)==104 && offsetof(PoimaGamePreferencePatchV1,owner)==8 && offsetof(PoimaGamePreferencePatchV1,expected_revision)==24 && offsetof(PoimaGamePreferencePatchV1,set_mask)==32 && offsetof(PoimaGamePreferencePatchV1,values)==40 && offsetof(PoimaGamePreferencePatchV1,reserved)==96);
static_assert(sizeof(PoimaGamePreferenceTicket)==24 && sizeof(PoimaGamePreferenceEnqueueV1)==40 && offsetof(PoimaGamePreferenceEnqueueV1,ticket)==8 && offsetof(PoimaGamePreferenceEnqueueV1,rejection)==32);
static_assert(sizeof(PoimaGamePreferenceResultV1)==56 && offsetof(PoimaGamePreferenceResultV1,ticket)==8 && offsetof(PoimaGamePreferenceResultV1,state)==32 && offsetof(PoimaGamePreferenceResultV1,accepted_revision)==40 && offsetof(PoimaGamePreferenceResultV1,error_code)==48);
static_assert(sizeof(PoimaGamePlayerPreferenceServicesV1)==256 && offsetof(PoimaGamePlayerPreferenceServicesV1,instances)==0 && offsetof(PoimaGamePlayerPreferenceServicesV1,preference_snapshot)==232 && offsetof(PoimaGamePlayerPreferenceServicesV1,preference_patch)==240 && offsetof(PoimaGamePlayerPreferenceServicesV1,preference_result)==248);
static_assert(sizeof(PoimaGameNavigationRequestV1)==64 && alignof(PoimaGameNavigationRequestV1)==8);
static_assert(offsetof(PoimaGameNavigationRequestV1,agent)==8 && offsetof(PoimaGameNavigationRequestV1,goal)==24 && offsetof(PoimaGameNavigationRequestV1,extents)==36);
static_assert(offsetof(PoimaGameNavigationRequestV1,max_polygons)==48 && offsetof(PoimaGameNavigationRequestV1,max_corners)==52 && offsetof(PoimaGameNavigationRequestV1,max_nodes)==56 && offsetof(PoimaGameNavigationRequestV1,reserved)==60);
static_assert(sizeof(PoimaGameNavigationPointV1)==12 && alignof(PoimaGameNavigationPointV1)==4);
static_assert(sizeof(PoimaGameNavigationResultV1)==128 && alignof(PoimaGameNavigationResultV1)==8);
static_assert(offsetof(PoimaGameNavigationResultV1,asset)==8 && offsetof(PoimaGameNavigationResultV1,status)==40 && offsetof(PoimaGameNavigationResultV1,flags)==44 && offsetof(PoimaGameNavigationResultV1,corner_count)==48 && offsetof(PoimaGameNavigationResultV1,polygons)==52);
static_assert(offsetof(PoimaGameNavigationResultV1,requested_start)==56 && offsetof(PoimaGameNavigationResultV1,projected_start)==68 && offsetof(PoimaGameNavigationResultV1,projected_end)==80 && offsetof(PoimaGameNavigationResultV1,reachable_end)==92);
static_assert(offsetof(PoimaGameNavigationResultV1,start_projection_distance)==104 && offsetof(PoimaGameNavigationResultV1,end_projection_distance)==112 && offsetof(PoimaGameNavigationResultV1,reserved)==120);
static_assert(sizeof(PoimaGameInstanceServicesV1)==232 && offsetof(PoimaGameInstanceServicesV1,navigation)==0 && offsetof(PoimaGameInstanceServicesV1,instance_node)==224);
static_assert(sizeof(PoimaGameNavigationServicesV1)==224 && offsetof(PoimaGameNavigationServicesV1,character)==0 && offsetof(PoimaGameNavigationServicesV1,navigation_path)==216);
static_assert(sizeof(PoimaGameCharacterInputV1)==48 && offsetof(PoimaGameCharacterInputV1,entity)==8 && offsetof(PoimaGameCharacterInputV1,move)==24 && offsetof(PoimaGameCharacterInputV1,look)==32 && offsetof(PoimaGameCharacterInputV1,flags)==40 && offsetof(PoimaGameCharacterInputV1,reserved)==44);
static_assert(sizeof(PoimaGameCharacterServicesV1)==216 && offsetof(PoimaGameCharacterServicesV1,animation)==0 && offsetof(PoimaGameCharacterServicesV1,character_input)==208);
static_assert(sizeof(PoimaUiId)==16 && sizeof(PoimaGameUiState)==40 && sizeof(PoimaGameUiPatch)==40 && sizeof(PoimaGameUiModalEdit)==24 && sizeof(PoimaGameUiControlEvent)==160);
static_assert(offsetof(PoimaGameUiState,kind)==8 && offsetof(PoimaGameUiState,text_bytes)==32 && offsetof(PoimaGameUiPatch,text)==16 && offsetof(PoimaGameUiPatch,mask)==28 && offsetof(PoimaGameUiModalEdit,change)==16);
static_assert(offsetof(PoimaGameUiControlEvent,sequence)==16 && offsetof(PoimaGameUiControlEvent,action)==32);
static_assert(offsetof(PoimaGameServices,ui_get)==144 && offsetof(PoimaGameServices,ui_edit)==152 && offsetof(PoimaGameServices,control_info)==160 && offsetof(PoimaGameServices,control_request)==168);
static_assert(sizeof(PoimaGameCall)==80 && sizeof(PoimaGameServices)==176 && sizeof(PoimaGameSound)==32 && sizeof(PoimaGameInput)==40);
static_assert(sizeof(PoimaTemplateId)==16 && sizeof(PoimaGameTransform)==80 && offsetof(PoimaGameTransform,rotation)==24 && offsetof(PoimaGameTransform,scale)==56);
static_assert(offsetof(PoimaGameServices,spawn)==120 && offsetof(PoimaGameServices,despawn)==128 && offsetof(PoimaGameServices,template_component_get)==136);
static_assert(sizeof(PoimaGameEntity)==160 && sizeof(PoimaGameRay)==72 && sizeof(PoimaGameHit)==88 && sizeof(PoimaGameMotion)==80);
static_assert(offsetof(PoimaGameServices,context)==8 && offsetof(PoimaGameServices,entity)==16 && offsetof(PoimaGameServices,sound)==40);
static_assert(offsetof(PoimaGameServices,animation_get)==48 && offsetof(PoimaGameServices,animation_set)==56);
static_assert(sizeof(PoimaGameAnimationCommand)==48 && offsetof(PoimaGameAnimationCommand,clip)==32 && offsetof(PoimaGameAnimationCommand,blend_ticks)==44);
static_assert(sizeof(PoimaGameAnimationTransition)==56 && offsetof(PoimaGameAnimationTransition,duration_ticks)==32 && offsetof(PoimaGameAnimationTransition,source_clip)==40);
static_assert(sizeof(PoimaGameAnimationState)==120 && offsetof(PoimaGameAnimationState,present)==44 && offsetof(PoimaGameAnimationState,transition)==64);
static_assert(sizeof(PoimaGameAnimationCommandV1)==64 && offsetof(PoimaGameAnimationCommandV1,command)==8 && offsetof(PoimaGameAnimationCommandV1,transition_mode)==56 && offsetof(PoimaGameAnimationCommandV1,reserved)==60);
static_assert(sizeof(PoimaGameAnimationStateV1)==136 && offsetof(PoimaGameAnimationStateV1,state)==8 && offsetof(PoimaGameAnimationStateV1,transition_mode)==128 && offsetof(PoimaGameAnimationStateV1,reserved)==132);
static_assert(sizeof(PoimaGameAnimationServicesV1)==192 && offsetof(PoimaGameAnimationServicesV1,baseline)==0 && offsetof(PoimaGameAnimationServicesV1,animation_get_extended)==176 && offsetof(PoimaGameAnimationServicesV1,animation_set_extended)==184);
static_assert(sizeof(PoimaGameAnimationLayerCommandV1)==80 && offsetof(PoimaGameAnimationLayerCommandV1,command)==8 && offsetof(PoimaGameAnimationLayerCommandV1,transition_mode)==56 && offsetof(PoimaGameAnimationLayerCommandV1,slot)==60);
static_assert(offsetof(PoimaGameAnimationLayerCommandV1,weight)==64 && offsetof(PoimaGameAnimationLayerCommandV1,weight_blend_ticks)==72 && offsetof(PoimaGameAnimationLayerCommandV1,reserved)==76);
static_assert(sizeof(PoimaGameAnimationLayerStateV1)==200 && offsetof(PoimaGameAnimationLayerStateV1,state)==8 && offsetof(PoimaGameAnimationLayerStateV1,transition_mode)==128 && offsetof(PoimaGameAnimationLayerStateV1,slot)==132);
static_assert(offsetof(PoimaGameAnimationLayerStateV1,layer_mode)==136 && offsetof(PoimaGameAnimationLayerStateV1,mask_nodes)==140 && offsetof(PoimaGameAnimationLayerStateV1,weight)==144 && offsetof(PoimaGameAnimationLayerStateV1,target_weight)==152);
static_assert(offsetof(PoimaGameAnimationLayerStateV1,weight_start_tick)==160 && offsetof(PoimaGameAnimationLayerStateV1,weight_duration_ticks)==168 && offsetof(PoimaGameAnimationLayerStateV1,weight_elapsed_ticks)==172);
static_assert(offsetof(PoimaGameAnimationLayerStateV1,weight_source)==176 && offsetof(PoimaGameAnimationLayerStateV1,weight_target)==184 && offsetof(PoimaGameAnimationLayerStateV1,weight_transition_present)==192 && offsetof(PoimaGameAnimationLayerStateV1,reserved)==196);
static_assert(sizeof(PoimaGameAnimationLayerServicesV1)==208 && offsetof(PoimaGameAnimationLayerServicesV1,animation)==0 && offsetof(PoimaGameAnimationLayerServicesV1,animation_layer_get)==192 && offsetof(PoimaGameAnimationLayerServicesV1,animation_layer_set)==200);
static_assert(offsetof(PoimaGameServices,save_info)==64 && offsetof(PoimaGameServices,save_request)==72 && offsetof(PoimaGameServices,save_result)==80);
static_assert(sizeof(PoimaGameComponentType)==56 && offsetof(PoimaGameComponentType,fingerprint)==16 && offsetof(PoimaGameComponentType,bytes)==48);
static_assert(offsetof(PoimaGameServices,component_query)==88 && offsetof(PoimaGameServices,component_get)==96 && offsetof(PoimaGameServices,component_set)==104 && offsetof(PoimaGameServices,entity_alive)==112);
static_assert(sizeof(PoimaGameSaveTicket)==24 && offsetof(PoimaGameSaveTicket,sequence)==16);
static_assert(sizeof(PoimaGameSaveRequest)==32 && offsetof(PoimaGameSaveRequest,slot)==8 && offsetof(PoimaGameSaveRequest,expected_generation)==16 && offsetof(PoimaGameSaveRequest,allow_recovery)==28);
static_assert(sizeof(PoimaGameSaveEnqueue)==32 && offsetof(PoimaGameSaveEnqueue,rejection)==24);
static_assert(sizeof(PoimaGameSaveResult)==344 && offsetof(PoimaGameSaveResult,requested_tick)==32 && offsetof(PoimaGameSaveResult,error_code)==60 && offsetof(PoimaGameSaveResult,diagnostic)==88);
static_assert(sizeof(PoimaGameSaveInfo)==104 && offsetof(PoimaGameSaveInfo,initiating_ticket)==32 && offsetof(PoimaGameSaveInfo,destination_high)==56 && offsetof(PoimaGameSaveInfo,recovered)==96);
#endif
