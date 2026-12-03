// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/scene.hpp"
#include "poima/water_flow.hpp"
#include <cmath>
#include <map>
#include <optional>
#include <span>

namespace poima {
inline constexpr std::uint32_t audio_rate=48000, audio_block=512, max_audio_clip_frames=60*audio_rate;
inline constexpr std::size_t max_audio_sources=64, max_audio_triangles=131072;
struct AudioClip { std::vector<float> samples; }; // Mono 48 kHz, finite [-1,1].
std::shared_ptr<const AudioClip> decode_wave(std::span<const std::byte> bytes);
std::shared_ptr<const AudioClip> decode_wave(std::span<const std::byte> bytes, std::uint32_t loop_crossfade_frames);
std::string encode_audio(const AudioClip& clip);
std::shared_ptr<const AudioClip> decode_audio(const std::string& bytes);
std::string audio_wave(std::span<const float> interleaved,std::uint16_t channels);
struct AcousticMaterial {
    std::array<float,3> absorption{.1f,.1f,.1f}, transmission{.1f,.05f,.01f};
    float scattering=.5f;
    bool enabled=true;
};
void validate_acoustic_material(const AcousticMaterial& material);
struct AudioBusRoute { std::string name;float gain=1; };
inline constexpr std::uint32_t audio_duck_attack_samples=audio_rate/50, audio_duck_release_samples=audio_rate*16/100;
struct AudioBusDucking { std::string target_bus;float gain=1; };
struct AudioWaterFlowProfile {
    std::string port;
    double full_discharge_m3_s;
    WaterFlowDirection direction;
};
inline constexpr double min_audio_full_discharge_m3_s=.000001, max_audio_full_discharge_m3_s=1'000'000;
struct AudioFoliageRustle {
    std::vector<std::string> stems;
    double onset_speed_m_s=0, full_speed_m_s=1;
    float floor_gain=0;
};
struct AudioRainGain {
    std::uint32_t full_rain_nm;
    float dry_gain=0,wet_gain=1;
};
struct AudioListenerDepthGain { double onset_depth_m,full_depth_m; };
struct AudioListenerRoomGain { std::string room;bool inside; };
struct AudioEmitter {
    std::string asset;
    std::shared_ptr<const AudioClip> clip;
    float gain=1;
    bool loop=false,enabled=true;
    // Authored route resolved from the frozen world. Omission selects unity gain.
    std::optional<AudioBusRoute> bus{};
    float bus_gain() const { return bus ? bus->gain : 1.0f; }
    std::optional<AudioWaterFlowProfile> water_flow{};
    std::optional<AudioBusDucking> ducking{};
    std::optional<AudioFoliageRustle> foliage_rustle{};
    std::optional<AudioRainGain> rain_gain{};
    std::optional<AudioListenerDepthGain> listener_depth_gain{};
    std::optional<AudioListenerRoomGain> listener_room_gain{};
    std::uint8_t max_presented_voices=0; // Zero keeps legacy presentation.
    bool has_gain_modulation() const { return water_flow || foliage_rustle || rain_gain || listener_depth_gain || listener_room_gain; }
};
struct AcousticGeometry {
    std::string entity;
    Matrix4 world=identity_matrix();
    std::shared_ptr<const MeshAsset> mesh; // Null selects a unit box.
    AcousticMaterial material;
};
struct AudioWaterFlowSample { double discharge_m3_s;float gain; };
struct AudioFoliageRustleSample {
    std::vector<std::optional<double>> stem_speeds;
    double rms_speed=0;
    float gain=0;
};
struct AudioRainGainSample { std::uint32_t rain_nm;float gain; };
struct AudioListenerDepthGainSample { double depth_m;float gain; };
struct AudioListenerRoomGainSample { double edge_distance_m;float power; };
struct AudioSource {
    std::string entity;
    AudioEmitter emitter;
    Matrix4 world;
    std::optional<AudioWaterFlowSample> water_flow{};
    std::optional<AudioFoliageRustleSample> foliage_rustle{};
    float flow_gain() const { return water_flow ? water_flow->gain : 1.0f; }
    std::optional<AudioRainGainSample> rain_gain{};
    std::optional<AudioListenerDepthGainSample> listener_depth_gain{};
    std::optional<AudioListenerRoomGainSample> listener_room_gain{};
    float modulation_gain() const {
        if (listener_room_gain) return std::sqrt(listener_room_gain->power);
        if (listener_depth_gain) return listener_depth_gain->gain;
        if (rain_gain) return rain_gain->gain;
        return foliage_rustle ? foliage_rustle->gain : flow_gain();
    }
};
struct AudioWaterMedium {
    double cutoff_hz;
    double gain;
    double submersion_m;
    double blend;
};
inline constexpr std::size_t max_audio_rooms=64;
inline constexpr std::size_t max_audio_room_sends=8;
inline constexpr double min_room_extent_m=.05, max_room_extent_m=4096;
inline constexpr double min_room_decay_s=.1, max_room_decay_s=8;
struct AudioRoom {
    std::array<double,3> half_extents{1,1,1};
    double decay_seconds=1, high_frequency_decay_seconds=.5, wet_gain=.25;
    std::uint8_t priority=0;
    double portal_send=0;
    double listener_fade_m=0;
    bool operator==(const AudioRoom&) const=default;
};
struct AudioRoomSelection {
    std::string entity;
    AudioRoom settings;
    std::optional<AudioRoom> listener_mix{};
    const AudioRoom& playback_settings() const { return listener_mix ? *listener_mix : settings; }
};
void validate_audio_room(const AudioRoom& room);
struct AudioRoomInstance {
    std::string entity;
    Matrix4 world=identity_matrix();
    AudioRoom settings;
    bool operator==(const AudioRoomInstance&) const=default;
};
inline constexpr std::size_t max_audio_portals=32;
inline constexpr std::size_t max_audio_portal_chain=4;
inline constexpr double min_audio_portal_extent_m=.05, max_audio_portal_extent_m=32;
struct AudioPortal {
    std::array<double,2> half_extents{.5,1};
    double gain=1;
};
void validate_audio_portal(const AudioPortal& portal);
struct AudioPortalInstance {
    std::string entity;
    Matrix4 world=identity_matrix();
    AudioPortal opening;
};
struct AudioSnapshot {
    Matrix4 listener=identity_matrix();
    std::vector<AcousticGeometry> geometry;
    std::vector<AudioSource> sources;
    bool early_reflections=false;
    std::optional<AudioWaterMedium> water_medium;
    std::optional<AudioRoomSelection> room;
    std::vector<AudioPortalInstance> portals;
    std::vector<AudioRoomInstance> room_volumes;
};
struct AudioReflection {
    std::string entity;
    std::uint32_t face=0;
    std::array<double,3> point{},direction{};
    double distance=0;
    std::uint32_t propagation_delay_samples=0;
    float distance_gain=1;
    std::array<float,3> bands{1,1,1};
};
struct AudioPortalCrossing {
    std::string entity;
    std::uint32_t sample=0, visible_samples=0;
    std::array<double,3> point{};
};
struct AudioPortalPath : AudioPortalCrossing {
    std::array<double,3> direction{};
    double distance=0;
    std::uint32_t propagation_delay_samples=0;
    float distance_gain=1;
    std::array<float,3> bands{1,1,1};
    // Earlier crossings in source-to-listener order. The inherited crossing
    // is the listener-facing aperture, including on a one-aperture route.
    std::vector<AudioPortalCrossing> approach;
};
struct AudioPath {
    std::string entity,asset;
    std::array<double,3> source{},listener{},direction{};
    double distance=0;
    std::uint32_t propagation_delay_samples=0;
    float distance_gain=1,occlusion=1;
    std::array<float,3> air{1,1,1},transmission{1,1,1};
    std::optional<AudioReflection> reflection;
    std::optional<AudioPortalPath> portal;
    std::string sending_room;
};
struct AudioRoomReturn {
    std::string entity;
    AudioRoom settings;
    std::optional<AudioPortalPath> route;
};
struct AudioReport {
    std::vector<AudioPath> paths;
    std::vector<float> samples; // Stereo 48 kHz, unclipped float mix.
    std::vector<AudioRoomReturn> room_returns;
    std::size_t triangles=0;
    double scene_ms=0,simulation_ms=0,dsp_ms=0,peak=0,rms=0;
    std::size_t over_range_samples=0;
    bool reflection_budget_exceeded=false;
    bool portal_budget_exceeded=false;
};
bool audio_available();
// Synchronous frozen-snapshot observation. No device, simulation clock changes,
// source cursor changes or background work. frames=0 requests paths only.
AudioReport observe_audio(const AudioSnapshot& snapshot,std::uint32_t frames=0);
inline constexpr std::uint64_t audio_tick_frames=audio_rate/60;
inline constexpr std::size_t max_emitting_sound_voices=64;
inline constexpr unsigned max_audio_emitter_concurrency=8;
struct SoundCommand { bool stop=false;std::string emitter;std::uint64_t voice=0;float gain=1; };
struct SoundVoice {
    std::uint64_t id=0,start_tick=0;
    std::optional<std::uint64_t> stop_sample;
    std::string emitter;
    AudioEmitter sound;
    float gain=1;
    bool presentation_suppressed=false;
    std::uint64_t end_sample() const;
    bool emitting(std::uint64_t sample) const;
};
// Authoritative, copyable logical voice state. DSP handles never enter gameplay
// rollback storage. Recent finished records permit presentation to observe
// short events even when a whole simulation tick exceeds the clip duration.
class SoundState {
    std::uint64_t next_=1;
    std::vector<SoundVoice> voices_;
public:
    std::uint64_t play(const std::string& emitter,const AudioEmitter& sound,std::uint64_t tick,float gain);
    void stop(std::uint64_t voice,std::uint64_t tick);
    // Removing emitter membership retires its logical records immediately;
    // surviving voice identities and allocation history remain unchanged.
    void retire_emitters(std::span<const std::string> emitters) noexcept;
    const std::vector<SoundVoice>& voices() const { return voices_; }
    std::uint64_t next_id() const { return next_; }
    // Portable logical state only; presentation must reset its DSP after restore.
    std::string save_state(std::uint64_t tick) const;
    void load_state(const std::string& state,std::uint64_t tick,const std::map<std::string,AudioEmitter>& emitters);
};
struct AudioDuckObservation {
    float applied_multiplier=1, target_multiplier=1;
    std::vector<std::uint64_t> active_triggers;
};
struct AudioStreamStats {
    std::uint64_t frames=0,blocks=0,voices_started=0,path_updates=0;
    double peak=0,dsp_ms=0;
    std::uint64_t over_range_samples=0;
    std::uint64_t reflection_handoffs=0;
    std::uint64_t voices_suppressed_by_emitter_limit=0;
    std::uint64_t room_transitions=0;
    bool room_reverb_used=false;
    std::uint64_t room_return_route_changes=0;
    bool room_returns_observed=false;
    std::uint64_t portal_handoffs=0;
    bool portals_observed=false, portal_budget_exceeded=false;
    std::map<std::string,AudioDuckObservation,std::less<>> ducking;
};
struct AudioLevelMeter {
    double peak=0,rms=0;
    std::uint64_t over_range_samples=0;
};
struct AudioBusMeters {
    std::uint64_t frames=0;
    AudioLevelMeter master,unassigned;
    std::map<std::string,AudioLevelMeter,std::less<>> buses;
};
// Persistent native direct/HRTF DSP, fed only after committed simulation ticks.
// Full 512-frame blocks are rendered up to (never beyond) committed time.
// finish renders/trims the final partial block. No audio device is required.
class AudioStream {
    struct Impl;std::unique_ptr<Impl> impl_;
public:
    AudioStream(std::uint64_t start_tick,const AudioSnapshot& initial);
    // Supplying the frozen catalog opts in to post-gain bus and final PCM meters.
    AudioStream(std::uint64_t start_tick,const AudioSnapshot& initial,
        const std::map<std::string,float,std::less<>>& buses);
    ~AudioStream();
    AudioStream(const AudioStream&)=delete;AudioStream& operator=(const AudioStream&)=delete;
    std::vector<float> advance(std::uint64_t tick,const AudioSnapshot& snapshot,const std::vector<SoundVoice>& voices,bool finish=false);
    AudioStreamStats stats() const;
    std::optional<AudioBusMeters> meters() const;
};
}
