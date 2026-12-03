// SPDX-License-Identifier: Apache-2.0
#include "poima/core.hpp"
#include "gpu_memory_json.hpp"
#include "vulkan_pipeline_cache_json.hpp"
#include "poima/navigation.hpp"
#include "poima/build_info.hpp"
#include "poima/build_metadata.hpp"

#include <algorithm>
#include <array>

namespace poima {
bool runtime_navigation_available() noexcept { return POIMA_SIMULATION!=0 && navigation::available(); }
const BuildMetadata& build_metadata() noexcept {
    static constexpr BuildMetadata metadata{
        POIMA_VERSION, POIMA_COMPILER_ID, POIMA_COMPILER_VERSION,
        POIMA_BUILD_SYSTEM, POIMA_BUILD_ARCH};
    return metadata;
}
namespace {
std::string quote(std::string_view value) {
    constexpr char hex[] = "0123456789abcdef";
    std::string result = "\"";
    for (const char raw : value) {
        const auto ch = static_cast<unsigned char>(raw);
        if (ch == '"' || ch == '\\') {
            result += '\\';
            result += static_cast<char>(ch);
        } else if (ch < 0x20) {
            result += "\\u00";
            result += hex[ch >> 4];
            result += hex[ch & 0xf];
        } else {
            result += static_cast<char>(ch);
        }
    }
    return result + '"';
}

std::string boolean(bool value) { return value ? "true" : "false"; }

Reply envelope(std::string_view command, std::string result, int exit_code = 0,
               std::string_view code = {}, std::string_view detail = {}) {
    const auto diagnostics = code.empty() ? "[]" :
        "[{\"code\":" + quote(code) + ",\"message\":" + quote(detail) + "}]";
    return {exit_code, "{\"protocol_version\":1,\"request_id\":null,\"command\":" + quote(command) +
        ",\"status\":" + quote(exit_code == 0 ? "ok" : "error") + ",\"result\":" + result +
        ",\"diagnostics\":" + diagnostics + "}"};
}

std::string build_info() {
    return "{\"version\":" + quote(POIMA_VERSION) + ",\"compiler\":" + quote(POIMA_COMPILER_ID) +
        ",\"compiler_version\":" + quote(POIMA_COMPILER_VERSION) +
        ",\"target_os\":" + quote(POIMA_BUILD_SYSTEM) + ",\"target_arch\":" + quote(POIMA_BUILD_ARCH) + "}";
}

struct Operation {
    std::string_view name;
    std::string_view summary;
    std::string_view arguments;
    std::string_view properties;
    std::string_view required;
};
constexpr std::array operations{
    Operation{"help", "List implemented commands and their CLI arguments.", "",
        "{}", "[]"},
    Operation{"version", "Inspect this compiled executable's version and toolchain.", "",
        "{}", "[]"},
    Operation{"capabilities", "Discover implemented features without loading a graphics driver.", "",
        "{}", "[]"},
    Operation{"doctor", "Inspect this host, optionally enumerating Vulkan devices.", "[--graphics] [--require-hardware]",
        R"({"graphics":{"type":"boolean","default":false},"require_hardware":{"type":"boolean","default":false,"description":"Implies graphics. Require an enumerated discrete/integrated Vulkan 1.3 device with a graphics queue; this is not renderer qualification."}})", "[]"},
    Operation{"world", "Open a persistent authored-world session over newline-delimited JSON-RPC 2.0.", "(<path.json> | --project <project-manifest>) [--development-profiles file.json]",
        R"({"path":{"type":"string","minLength":1,"description":"World file; parent directory must exist. Reserves .lock/.pending/.previous sidecars. Use world.describe inside the session for method schemas."},"project":{"type":"string","minLength":1,"description":"An existing project manifest with a valid entry world."},"development_profiles":{"type":"string","minLength":1,"description":"Host-owned trusted build profile file; no RPC can configure tools."}})", "[]"},
    Operation{"asset-catalog", "Read cooked asset labels without taking the world's writer lock.", "<world.json> (asset.catalog parameters on standard input)",
        R"({"path":{"type":"string","minLength":1},"stdin":{"type":"object","description":"One JSON-RPC asset.catalog parameter object up to 4096 input bytes. Use world.describe for parameter and result schemas."}})", "[\"path\",\"stdin\"]"},
    Operation{"serve", "Host one authoritative world for same-user local clients.", "(<world.json> | --project <project-manifest>) --endpoint <name> [--development-profiles file.json]",
        R"({"world":{"type":"string","minLength":1},"project":{"type":"string","minLength":1,"description":"An existing project manifest with a valid entry world."},"endpoint":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"development_profiles":{"type":"string","minLength":1}})", "[\"endpoint\"]"},
    Operation{"connect", "Bridge newline-delimited JSON-RPC to a running local world/editor host.", "<endpoint> [--timeout-ms N]",
        R"({"endpoint":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"timeout_ms":{"type":"integer","minimum":100,"maximum":600000,"default":30000}})", "[\"endpoint\"]"},
    Operation{"mcp", "Expose native authoring, restricted draft authoring or revision-pinned review tools over MCP stdio.", "(--project <project-manifest> | --world <world.json>) [--development-profiles file.json] | --project <draft-manifest> --draft [--gameplay-source] | --endpoint <name> [--timeout-ms N] [--review-revision N]",
        R"({"world":{"type":"string","minLength":1},"project":{"type":"string","minLength":1,"description":"An existing project manifest with a valid entry world."},"endpoint":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"timeout_ms":{"type":"integer","minimum":100,"maximum":600000,"default":30000},"review_revision":{"type":"integer","minimum":0,"maximum":9007199254740991,"description":"Shared endpoint only. Restrict MCP to read-only tools and pin authored inspection to this live revision."},"development_profiles":{"type":"string","minLength":1},"draft":{"const":true,"description":"Open a standalone project with a valid draft lineage marker and restrict authoring to that draft's scene and assets."},"gameplay_source":{"const":true,"description":"Optional with --draft. Allow guarded reads and writes of C# files under the draft's gameplay-src directory."}})", "[]"},
    Operation{"project", "Create, inspect or configure projects, adopt verified native gameplay, export or share a native game bundle and recover a verified project checkpoint.", "create <directory> --name <name> [--gameplay] | inspect <project-manifest> | package list | package install <project-manifest> --request <request.json> | splash <project-manifest> --enabled true|false --expected-manifest-sha256 SHA256 | configure <project-manifest> --patch JSON --expected-manifest-sha256 SHA256 | adopt-gameplay <project-manifest> --artifact <descriptor.json> --request <request.json> | build <project-manifest> --output <new-directory> --runtime <installed-runtime> | checkpoint <project-manifest> --output <new-directory> | draft <checkpoint.json> --output <new-directory> --expected-base-sha256 SHA256 | draft-changes <checkpoint.json> --draft <draft-manifest> --expected-base-sha256 SHA256 | integrate <checkpoint.json> --output <new-directory> --request file.json | history <history-directory> --project-id <id> | versions <history-directory> --project-id <id> [--before <directory>] | keep <project-manifest> --checkpoint <checkpoint.json> --expected-snapshot-sha256 SHA256 | recover <checkpoint.json> --output <new-directory> [--expected-snapshot-sha256 SHA256] | share <checkpoint.json> --expected-bundle-sha256 SHA256 --output <new-file.zip>",
        R"({"action":{"enum":["create","inspect","splash","configure","adopt-gameplay","build","checkpoint","draft","draft-changes","integrate","history","versions","keep","recover","share"]},"project_id":{"type":"string","pattern":"^[0-9a-f]{32}$"},"path":{"type":"string","minLength":1},"name":{"type":"string","minLength":1},"gameplay":{"type":"boolean","default":false,"description":"Create editable C# starter source."},"output":{"type":"string","minLength":1},"expected_bundle_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$","description":"Required for share. Hash of the retained verified game manifest."},"checkpoint":{"type":"string","minLength":1,"description":"Candidate checkpoint.json required by keep."},"expected_snapshot_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$","description":"Exact snapshot from project history. Required for keep and optional for recover."},"enabled":{"type":"boolean","description":"Startup splash for the next exported build."},"patch":{"type":"string","minLength":1,"maxLength":65536,"description":"Configure only. Inline JSON object up to 64 KiB. Accepts audio, early_reflections, and startup_splash as Booleans, plus startup_render (null to clear, or a replacement object with optional lighting_path, post_aa, reconstruction, samples). Enabling early_reflections requires audio:true."},"expected_manifest_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$","description":"Required for splash and configure. Read manifest_sha256 from project inspect."},"expected_base_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$","description":"Required for draft and draft-changes. Exact SHA-256 of the base checkpoint metadata."},"draft_manifest":{"type":"string","minLength":1,"description":"Absolute draft project manifest for draft-changes."},"before":{"type":"string","minLength":1,"description":"Exclusive directory-name cursor from the preceding versions page."},"runtime":{"type":"string","minLength":1},"artifact":{"type":"string","minLength":1},"request":{"type":"string","minLength":1,"description":"Regular JSON file. For adopt-gameplay, at most 64 KiB with artifact and project hashes. For integrate, at most 1 MiB with a base SHA-256, draft file selections, and either pinned draft world hashes or an explicit world transaction."}})", "[\"action\",\"path\"]"},
    Operation{"game", "Verify a portable game bundle, launch its native player or host its runtime for agents without modifying packaged content.", "inspect <game.json> [--expected-bundle-sha256 SHA256] | verify <game.json> --suite file.json [--report external.json] [--expected-bundle-sha256 SHA256] [--expected-suite-sha256 SHA256] [--completed-exit true|false] | stdio <game.json> [--save-root external-directory] [--save-write-mode synchronous|background] | serve <game.json> --endpoint <name> [--save-root external-directory] [--save-write-mode synchronous|background] | run <game.json> [--gpu N] [--frames N | --replay segments.json] [--capture external.bmp] [--report external.json] [--default-save-root true|false] [--save-root external-directory] [--save-write-mode synchronous|background] [--width N] [--height N] [--lighting-path forward|deferred] [--gpu-visibility true|false] [--post-aa none|fxaa] [--reconstruction none|fsr3_native|fsr3_quality|fsr3_balanced|fsr3_performance] [--samples 1|4] [--viewmodel-samples 1|2|4|8] [--frames-in-flight 1|2] [--settings-profile external.poima-settings.json] [--settings-revision N] [--settings-overrides JSON]",
        R"({"action":{"enum":["inspect","verify","run","serve","stdio"]},"suite":{"type":"string","minLength":1,"description":"Required by verify; a gameplay verification suite."},"expected_bundle_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"expected_suite_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},"completed_exit":{"type":"boolean","default":false,"description":"Verify only. With a report, exit zero for any completed check outcome. Inspect passed."},"endpoint":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$","description":"Required by serve; existing same-user local JSON-RPC/MCP transport."},"manifest":{"type":"string","minLength":1},"gpu":{"type":"integer","minimum":0,"maximum":4095},"frames":{"type":"integer","minimum":1,"maximum":36000},"replay":{"type":"string","minLength":1},"capture":{"type":"string","minLength":1},"report":{"type":"string","minLength":1},"save_root":{"type":"string","minLength":1,"description":"Existing checkpoint storage folder outside the immutable bundle; overrides default_save_root. Without either option saving is disabled."},"default_save_root":{"type":"boolean","default":false,"description":"Run only. When true and save_root is absent, creates the Windows LOCALAPPDATA/Poima/Games/project_id/Saves directory. Direct run defaults false; the exported Windows launcher selects true."},"save_write_mode":{"enum":["synchronous","background"],"default":"synchronous","description":"Requires save_root, or default_save_root:true for run; selects gameplay write storage mode. Loads remain synchronous."},"width":{"type":"integer","minimum":128,"maximum":4096,"default":960},"height":{"type":"integer","minimum":128,"maximum":4096,"default":540},"gpu_visibility":{"type":"boolean","default":false},"lighting_path":{"type":"string","enum":["forward","deferred"],"default":"forward","description":"Run only. Omission inherits the authored startup lighting path, or forward if absent. Deferred requires one world sample."},"post_aa":{"type":"string","enum":["none","fxaa"],"default":"none","description":"Run only. Omission inherits authored startup post AA, or none if absent. FXAA uses one world sample and requires reconstruction=none."},"reconstruction":{"type":"string","enum":["none","fsr3_native","fsr3_quality","fsr3_balanced","fsr3_performance"],"default":"none","description":"Run only. Omission inherits authored startup reconstruction, or none if absent. Enabled reconstruction requires the fsr3_upscaler capability and one world sample."},"samples":{"enum":[1,4],"description":"An explicit sample count wins if compatible with the selected rendering options. Deferred, FXAA, reconstruction and textured particle sprites require 1. Otherwise authored startup samples take precedence over graphics preferences, with 4 as the legacy default."},"viewmodel_samples":{"type":"integer","enum":[1,2,4,8],"default":1},"frames_in_flight":{"enum":[1,2],"default":2},"settings_profile":{"type":"string","minLength":1,"description":"Existing portable preferences outside the immutable bundle; relative CLI paths use the launch working directory."},"settings_revision":{"type":"integer","minimum":0,"maximum":9007199254740991},"settings_overrides":{"type":"string","maxLength":65536,"description":"Sparse JSON object validated by settings.describe; does not write the profile."}})", "[\"action\",\"manifest\"]"},
    Operation{"schema", "Discover an implemented command's request schema.", "<command>",
        R"({"command":{"type":"string","enum":["help","version","capabilities","doctor","schema","render-smoke","world","asset-catalog","editor","serve","connect","mcp","project","game"]}})", "[\"command\"]"},
    Operation{"editor", "Open the optional native authoring editor over shared world operations.",
        "<world.json> [--endpoint name] [--layout path.ini | --no-layout] [--gpu N] [--samples 1|4] [--viewmodel-samples 1|2|4|8] [--frames N] [--width N] [--height N] [--capture path.bmp] [--script path.json] [--report path.json]",
        R"({"world":{"type":"string","minLength":1},"layout":{"type":"string","minLength":1},"no_layout":{"type":"boolean","default":false},"endpoint":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$"},"gpu":{"type":"integer","minimum":0,"maximum":4095},"samples":{"enum":[1,4],"default":4},"viewmodel_samples":{"type":"integer","enum":[1,2,4,8],"default":1},"frames":{"type":"integer","minimum":1,"maximum":36000},"width":{"type":"integer","minimum":640,"maximum":4096,"default":1440},"height":{"type":"integer","minimum":640,"maximum":4096,"default":900},"capture":{"type":"string","minLength":1},"script":{"type":"string","minLength":1},"report":{"type":"string","minLength":1}})", "[\"world\"]"},
    Operation{"render-smoke", "Present a bounded Vulkan triangle test; optionally save the final GPU frame as BMP.",
        "[--frames N] [--width N] [--height N] [--gpu N] [--allow-software] [--capture path.bmp]",
        R"({"frames":{"type":"integer","minimum":1,"maximum":10000,"default":120},"width":{"type":"integer","minimum":128,"maximum":4096,"default":960},"height":{"type":"integer","minimum":128,"maximum":4096,"default":540},"gpu":{"type":"integer","minimum":0,"maximum":4095,"description":"Vulkan device enumeration index; omission prefers a discrete GPU."},"allow_software":{"type":"boolean","default":false},"capture":{"type":"string","minLength":1,"description":"Optional BMP output path; overwrites an existing file."}})", "[]"}
};

std::string operation_list() {
    std::string json = "[";
    for (const auto& operation : operations) {
        if (json.size() > 1) json += ',';
        json += "{\"name\":" + quote(operation.name) + ",\"summary\":" + quote(operation.summary) +
            ",\"arguments\":" + quote(operation.arguments) + ",\"mutates_project\":" + boolean(operation.name == "world" || operation.name == "editor" || operation.name == "serve" || operation.name == "connect" || operation.name == "mcp" || operation.name == "project") + "}";
    }
    return json + ']';
}

std::string graphics_json(const GraphicsProbe& probe) {
    std::string devices = "[";
    for (const auto& device : probe.devices) {
        if (devices.size() > 1) devices += ',';
        devices += "{\"name\":" + quote(device.name) + ",\"type\":" + quote(device.type) +
            ",\"api_version\":" + quote(device.api_version) +
            ",\"vendor_id\":" + std::to_string(device.vendor_id) +
            ",\"device_id\":" + std::to_string(device.device_id) +
            ",\"hardware\":" + boolean(device.hardware) +
            ",\"api_at_least_1_3\":" + boolean(device.api_at_least_1_3) +
            ",\"graphics_queue\":" + boolean(device.graphics_queue) + '}';
    }
    return "{\"status\":" + quote(probe.status) + ",\"loader_api_version\":" + quote(probe.loader_api_version) +
        ",\"detail\":" + quote(probe.detail) + ",\"devices\":" + devices + "]}";
}
} // namespace

Reply capabilities() {
    return envelope("capabilities", "{\"build\":" + build_info() + ",\"commands\":" + operation_list() +
        ",\"features\":{\"asset_provenance\":true,\"native_cli\":true,\"host_inspection\":true,\"vulkan_device_inspection\":" +
        boolean(POIMA_VULKAN_PROBE != 0) +
        ",\"render_smoke\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"fsr3_upscaler\":" + boolean(POIMA_FSR3_UPSCALER != 0 && POIMA_RENDER_SMOKE != 0) +
        ",\"auto_exposure\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"tone_mapping\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"tone_mapping_aces2_sdr\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"screen_contact_shadows\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"irradiance_volumes\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"solar_irradiance\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"screen_diffuse_bounce\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"screen_diffuse_bounce_half_resolution\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"water_atmosphere_reflection\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"atmosphere_sky\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"orbital_atmosphere\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"aerial_perspective\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"volumetric_clouds\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"cloud_shadows\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"cloud_depth_composition\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"sound_events\":" + boolean(POIMA_SIMULATION != 0) + ",\"audio_stream_capture\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) + ",\"audio_authoring\":true,\"wav_import\":true,\"audio_capture\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_room_reverb\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_room_listener_fade\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_room_portal_returns\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_room_return_committed_samples_v1\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_bus_ducking\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_foliage_rustle\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_rain_gain\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_listener_depth_gain\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_listener_room_gain\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_emitter_concurrency\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"footstep_release_audio\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_portals\":" + boolean(POIMA_AUDIO != 0) +
        ",\"audio_water_flow\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"audio_device_playback\":" + boolean(POIMA_AUDIO != 0 && POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"player_early_reflections\":" + boolean(POIMA_AUDIO != 0 && POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_listener_audio\":" + boolean(POIMA_AUDIO != 0 && POIMA_SIMULATION != 0) +
        ",\"water_optics\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_sheets\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_sheet_aeration\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_impact_foam\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_refraction\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_screen_space_underwater_tir\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_caustics\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_shore_foam\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_foam_bathymetry\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_foam_surface\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_foam_transport\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_continuous_surface\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_terrain_fit\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_surface_swell\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_surface_wakes\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_buoyancy\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_body_displacement\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_storage\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_reservoirs\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_overflow\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_currents\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"foliage_weather_wind\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"foliage_water_current\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"particle_water_contact\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"particle_water_flow\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"water_swell_variation\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_rough_reflection\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_solar_scattering\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_sun_shafts\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_offshore\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"water_sprite_optics\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"navigation\":" + boolean(runtime_navigation_available()) +
        ",\"physics_queries\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"kinematic_motion\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"managed_gameplay\":" + boolean(POIMA_MANAGED_GAMEPLAY != 0) +
        ",\"gameplay_reload\":" + boolean(POIMA_MANAGED_GAMEPLAY != 0) +
        ",\"native_aot_gameplay\":" + boolean(POIMA_NATIVE_GAMEPLAY != 0) +
        ",\"simulation\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"player_viewport\":" + boolean(POIMA_SIMULATION != 0 && POIMA_RENDER_SMOKE != 0) +
        ",\"game_runtime_service\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"scene_capture\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"render_diagnostics\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"vulkan_pipeline_cache\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"frustum_culling\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"draw_instancing\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"gpu_visibility\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"mesh_lod\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"model_vertex_colors\":true"
        ",\"mesh_lod_anchor\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"surface_layer\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"surface_layer_triplanar\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"diffuse_transmission\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"geometric_specular_aa\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"alpha_coverage_images\":true" +
        ",\"normal_variance_images\":true" +
        ",\"bc7_material_images\":true" +
        ",\"material_displacement\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"snow_material_displacement\":" + boolean(POIMA_RENDER_SMOKE != 0 && POIMA_SIMULATION != 0) +
        ",\"shadow_maps\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"light_authoring\":true,\"punctual_lighting\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"material_texture_authoring\":true,\"normal_mapping\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"pbr_texture_maps\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"gamepad_profiles\":true,\"gamepad_devices\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"player_settings_profiles\":true,\"input_profiles\":true,\"keyboard_mouse_rebinding\":true,\"gpu_skinning\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"animation_asset_capture\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"animation_rig_authoring\":true,\"runtime_clip_playback\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"runtime_animation_rates\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"runtime_inertial_transitions\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"runtime_animation_layers\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"runtime_animation_jobs\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"physical_rig_authoring\":true,\"runtime_physical_rigs\":" + boolean(POIMA_SIMULATION != 0) +
        ",\"compiled_gameplay_inertial_transitions\":" + boolean(POIMA_SIMULATION != 0 && (POIMA_MANAGED_GAMEPLAY != 0 || POIMA_NATIVE_GAMEPLAY != 0)) +
        ",\"static_gltf_import\":true,\"fbx_model_import\":true,\"native_job_executor\":true,\"native_job_profiling\":true,\"exact_skeleton_animation_composition\":true,\"static_texture_import\":true,\"pbr_material_factors\":" + boolean(POIMA_RENDER_SMOKE != 0) +
        ",\"renderer\":false,\"scene_editing\":true,\"animation\":false,\"animation_asset_sampling\":true,\"vfx\":false,"
        "\"hot_reload\":false,\"mcp\":true,\"native_world_session\":true,\"local_session_transport\":true,\"shared_world_host\":true,\"world_undo\":true,\"project_manifests\":true,\"native_game_bundles\":true,\"editor\":" + boolean(POIMA_EDITOR != 0) + "},\"qualification\":\"bootstrap_with_authored_world\"}");
}

Reply doctor(DoctorOptions options) {
    const auto host = inspect_host();
    const auto graphics = (options.graphics || options.require_hardware) ? inspect_vulkan() :
        GraphicsProbe{"not_requested", "", "Use --graphics to enumerate Vulkan devices.", {}};
    const bool hardware_found = std::any_of(graphics.devices.begin(), graphics.devices.end(),
        [](const GraphicsDevice& device) {
            return device.hardware && device.api_at_least_1_3 && device.graphics_queue;
        });
    const auto result = "{\"build\":" + build_info() + ",\"host\":{\"os\":" + quote(host.os) +
        ",\"kernel\":" + quote(host.kernel) + ",\"wsl\":" + boolean(host.wsl) +
        ",\"logical_cpus\":" + std::to_string(host.logical_cpus) +
        ",\"physical_memory_bytes\":" + std::to_string(host.physical_memory_bytes) +
        "},\"graphics\":" + graphics_json(graphics) +
        ",\"hardware_vulkan13_found\":" + boolean(hardware_found) +
        ",\"renderer_qualified\":false}";
    if (graphics.status == "error") {
        return envelope("doctor", result, 4, "graphics_probe_failed", graphics.detail);
    }
    if (options.require_hardware && !hardware_found) {
        return envelope("doctor", result, 3, "hardware_vulkan13_unavailable",
            "No discrete/integrated Vulkan 1.3 device with a graphics queue was enumerated. Inspect graphics.status and devices.");
    }
    return envelope("doctor", result);
}

Reply render_smoke(const RenderOptions& options) {
    if (options.frames < 1 || options.frames > 10000 || options.width < 128 || options.width > 4096 ||
        options.height < 128 || options.height > 4096 || options.gpu < -1 || options.gpu > 4095)
        return usage_error("Render bounds: frames 1..10000, width/height 128..4096, GPU index 0..4095.");
    const auto report = run_render_smoke(options);
    const auto result = "{\"build\":" + build_info() + ",\"available\":" + boolean(report.available) +
        ",\"pattern\":\"rgb_triangle_v1\",\"gpu\":" + quote(report.gpu_name) +
        ",\"hardware\":" + boolean(report.hardware) + ",\"frames_presented\":" + std::to_string(report.frames_presented) +
        ",\"width\":" + std::to_string(report.width) + ",\"height\":" + std::to_string(report.height) +
        ",\"capture_written\":" + boolean(report.capture_written) + ",\"capture_path\":" +
        (report.capture_written ? quote(options.capture) : "null") +
        ",\"nvrhi_errors\":" + std::to_string(report.validation_errors) +
        ",\"memory_budget\":" + gpu_memory::to_json(report.diagnostics.memory_budget).dump() +
        (report.diagnostics.vulkan_pipeline_cache ? ",\"vulkan_pipeline_cache\":" +
            vulkan_pipeline_cache_json(*report.diagnostics.vulkan_pipeline_cache).dump() : "") +
        ",\"renderer_qualified\":false,\"detail\":" + quote(report.detail) + "}";
    if (!report.available) return envelope("render-smoke", result, 3, "render_smoke_not_built", report.detail);
    if (!report.success) return envelope("render-smoke", result, 4, "render_smoke_failed", report.detail);
    return envelope("render-smoke", result);
}

Reply schema(std::string_view command) {
    const auto found = std::find_if(operations.begin(), operations.end(),
        [command](const Operation& operation) { return operation.name == command; });
    if (found == operations.end()) {
        return envelope("schema", "null", 2, "unknown_command", "Unknown schema command: " + std::string(command));
    }
    return envelope("schema", "{\"$schema\":\"https://json-schema.org/draft/2020-12/schema\",\"title\":" +
        quote(found->name) + ",\"description\":" + quote(found->summary) +
        ",\"type\":\"object\",\"additionalProperties\":false,\"properties\":" +
        std::string(found->properties) + ",\"required\":" + std::string(found->required) +
        (command=="game" ? R"(,"allOf":[{"if":{"properties":{"action":{"const":"verify"}}},"then":{"required":["suite"]},"else":{"not":{"required":["suite"]}}},{"if":{"required":["expected_bundle_sha256"]},"then":{"properties":{"action":{"enum":["inspect","verify"]}}}},{"if":{"anyOf":[{"required":["expected_suite_sha256"]},{"required":["completed_exit"]}]},"then":{"properties":{"action":{"const":"verify"}}}},{"if":{"required":["completed_exit"],"properties":{"completed_exit":{"const":true}}},"then":{"required":["report"]}},{"if":{"required":["default_save_root"]},"then":{"properties":{"action":{"const":"run"}}}},{"if":{"required":["save_write_mode"]},"then":{"anyOf":[{"required":["save_root"]},{"required":["default_save_root"],"properties":{"action":{"const":"run"},"default_save_root":{"const":true}}}]}},{"if":{"required":["lighting_path"]},"then":{"properties":{"action":{"const":"run"}}}},{"if":{"anyOf":[{"required":["post_aa"]},{"required":["reconstruction"]}]},"then":{"properties":{"action":{"const":"run"}}}},{"if":{"required":["reconstruction"],"properties":{"reconstruction":{"not":{"const":"none"}}}},"then":{"properties":{"post_aa":{"const":"none"}}}},{"if":{"anyOf":[{"required":["lighting_path"],"properties":{"lighting_path":{"const":"deferred"}}},{"required":["post_aa"],"properties":{"post_aa":{"const":"fxaa"}}},{"required":["reconstruction"],"properties":{"reconstruction":{"not":{"const":"none"}}}}]},"then":{"properties":{"samples":{"const":1,"default":1}}},"else":{"properties":{"samples":{"default":4}}}}])" : "") +
        (command=="project" ? R"(,"allOf":[{"if":{"properties":{"action":{"const":"configure"}}},"then":{"required":["patch","expected_manifest_sha256"]},"else":{"not":{"required":["patch"]}}}])" : "") +
        (command=="world" ? R"(,"oneOf":[{"required":["path"]},{"required":["project"]}])" : "") +
        (command=="serve" ? R"(,"oneOf":[{"required":["world"]},{"required":["project"]}])" : "") +
        (command=="mcp" ? R"(,"dependentRequired":{"gameplay_source":["draft"]},"oneOf":[
            {"required":["world"],"not":{"anyOf":[{"required":["endpoint"]},{"required":["timeout_ms"]},{"required":["review_revision"]},{"required":["draft"]}]}},
            {"required":["project"],"not":{"anyOf":[{"required":["endpoint"]},{"required":["timeout_ms"]},{"required":["review_revision"]},{"required":["draft","development_profiles"]}]}},
            {"required":["endpoint"],"not":{"anyOf":[{"required":["world"]},{"required":["project"]},{"required":["development_profiles"]},{"required":["draft"]}]}}
        ])" : "") + "}");
}

Reply version() { return envelope("version", build_info()); }

Reply help() {
    return envelope("help", "{\"usage\":\"poima <command> [arguments]\",\"commands\":" + operation_list() +
        ",\"exit_codes\":{\"0\":\"request completed; inspect nested capability status\","
        "\"2\":\"invalid arguments\",\"3\":\"required capability unavailable\",\"4\":\"execution/internal failure\"}}");
}

Reply usage_error(std::string_view detail) {
    return envelope("cli", "null", 2, "invalid_arguments", detail);
}
} // namespace poima
