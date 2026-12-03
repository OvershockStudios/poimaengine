// SPDX-License-Identifier: Apache-2.0
#include "input_profile_store.hpp"
#include "project_io_path.hpp"
#include "world_storage.hpp"
#include "asset_store.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <limits>
#include <set>

namespace poima::input_profiles {
namespace {
constexpr std::uint64_t max_revision=9007199254740991ULL;
constexpr std::size_t max_bytes=64*1024,max_receipts=32;
constexpr std::array<const char*,6> action_names{"forward","backward","left","right","jump","use"};
constexpr std::array<const char*,5> suffixes{"",".lock",".pending",".previous",".previous.pending"};
void require(bool value,const std::string& message,int code=-32602) { if(!value)throw ProfileError(code,message); }
void fields(const Json& value,std::initializer_list<const char*> names) {
    require(value.is_object(),"Expected an input profile object.");
    require(value.size()==names.size(),"Input profile object has missing or unknown fields.");
    for(const auto* name:names)require(value.contains(name),std::string("Missing input profile field: ")+name);
}
std::uint64_t revision(const Json& value) {
    require(value.is_number_integer(),"Input revision must be a safe nonnegative JSON integer.");
    if(value.is_number_unsigned()) { const auto result=value.get<std::uint64_t>();require(result<=max_revision,"Input revision exceeds the safe JSON integer range.");return result; }
    const auto result=value.get<std::int64_t>();require(result>=0 && std::uint64_t(result)<=max_revision,"Input revision exceeds the safe JSON integer range.");return std::uint64_t(result);
}
std::string request_id(const Json& value) {
    require(value.is_string(),"Input request ID must be a string.");const auto result=value.get<std::string>();
    require(result.size()==32 && std::all_of(result.begin(),result.end(),[](char c) { return (c>='0' && c<='9') || (c>='a' && c<='f'); }),"Input request ID must contain 32 lowercase hexadecimal characters.");return result;
}
const char* select_format(bool gamepad,bool actions,bool chords) noexcept {
    if(chords)return "poima.input.v4";
    if(actions)return "poima.input.v3";
    return gamepad ? "poima.input.v2" : "poima.input.v1";
}
const char* profile_format(const Json& profile) {
    return select_format(profile.contains("gamepad"),profile.contains("actions"),profile.contains("chords"));
}
StickProfile parse_stick(const Json& value) {
    fields(value,{"stick","inner_deadzone","outer_deadzone","response","invert_x","invert_y"});
    require(value.at("stick").is_string(),"Gamepad stick selector must be a string.");
    const auto stick=value.at("stick").get<std::string>();
    require(stick=="none" || stick=="left" || stick=="right","Gamepad stick selector must be none, left or right.");
    StickProfile result;result.stick=stick=="none" ? GamepadStick::none : stick=="left" ? GamepadStick::left : GamepadStick::right;
    for(const auto* name:{"inner_deadzone","outer_deadzone","response"})require(value.at(name).is_number(),"Gamepad deadzones and response must be numeric.");
    for(const auto* name:{"invert_x","invert_y"})require(value.at(name).is_boolean(),"Gamepad axis inversion must be boolean.");
    result.inner_deadzone=value.at("inner_deadzone").get<double>();result.outer_deadzone=value.at("outer_deadzone").get<double>();result.response=value.at("response").get<double>();
    result.invert_x=value.at("invert_x").get<bool>();result.invert_y=value.at("invert_y").get<bool>();return result;
}
Json stick_json(const StickProfile& profile) {
    return {{"stick",profile.stick==GamepadStick::none ? "none" : profile.stick==GamepadStick::left ? "left" : "right"},
        {"inner_deadzone",profile.inner_deadzone},{"outer_deadzone",profile.outer_deadzone},{"response",profile.response},
        {"invert_x",profile.invert_x},{"invert_y",profile.invert_y}};
}
InputProfile parse_profile(const Json& value) {
    if(value.contains("chords") && value.contains("gamepad"))
        fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y","gamepad","actions","chords"});
    else if(value.contains("chords"))
        fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y","actions","chords"});
    else if(value.contains("actions") && value.contains("gamepad"))fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y","gamepad","actions"});
    else if(value.contains("actions"))fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y","actions"});
    else if(value.contains("gamepad"))fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y","gamepad"});
    else fields(value,{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y"});
    const auto& bindings=value.at("bindings");fields(bindings,{"forward","backward","left","right","jump","use"});
    InputProfile result;
    for(std::size_t i=0;i<action_names.size();++i) {
        const auto& ids=bindings.at(action_names[i]);require(ids.is_array() && ids.size()<=4,"Each action permits zero to four input controls.");
        for(const auto& id:ids) { require(id.is_string(),"Input control ID must be a string.");result.bindings[i].push_back(id.get<std::string>()); }
    }
    for(const auto* name:{"sensitivity_x","sensitivity_y"})require(value.at(name).is_number(),"Mouse sensitivity must be numeric.");
    for(const auto* name:{"invert_x","invert_y"})require(value.at(name).is_boolean(),"Mouse axis inversion must be boolean.");
    result.sensitivity_x=value.at("sensitivity_x").get<double>();result.sensitivity_y=value.at("sensitivity_y").get<double>();
    result.invert_x=value.at("invert_x").get<bool>();result.invert_y=value.at("invert_y").get<bool>();
    if(value.contains("actions")) {
        const auto& actions=value.at("actions");
        require(actions.is_object() && actions.size()<=input_action_limit,"Named actions require an object with at most 32 entries.");
        result.actions.emplace();
        for(const auto& [name,ids]:actions.items()) {
            require(valid_input_action_name(name),"Invalid named input action: "+name);
            require(ids.is_array() && ids.size()<=4,"Each named action permits zero to four input controls.");
            auto& controls=(*result.actions)[name];
            for(const auto& id:ids) {
                require(id.is_string(),"Input control ID must be a string.");controls.push_back(id.get<std::string>());
            }
        }
    }
    if(value.contains("chords")) {
        const auto& rows=value.at("chords");
        require(rows.is_object() && rows.size()<=input_action_limit,"Keyboard chords require an object with at most 32 entries.");
        result.chords.emplace();
        for(const auto& [name,alternatives]:rows.items()) {
            require(alternatives.is_array() && alternatives.size()<=4,"Each chord row permits zero to four alternatives.");
            auto& chords=(*result.chords)[name];
            for(const auto& keys:alternatives) {
                require(keys.is_array() && keys.size()>=2 && keys.size()<=input_chord_max_keys,"A keyboard chord requires two to four keys.");
                auto& chord=chords.emplace_back();
                for(const auto& key:keys) {
                    require(key.is_string(),"A keyboard chord key ID must be a string.");
                    chord.push_back(key.get<std::string>());
                }
            }
        }
    }
    if(value.contains("gamepad")) {
        const auto& pad=value.at("gamepad");fields(pad,{"move","look","look_degrees_per_second","trigger_press","trigger_release"});
        GamepadProfile settings;settings.move=parse_stick(pad.at("move"));settings.look=parse_stick(pad.at("look"));
        const auto& rates=pad.at("look_degrees_per_second");require(rates.is_array() && rates.size()==2,"Gamepad look rates require [yaw,pitch].");
        for(std::size_t i=0;i<2;++i) { require(rates[i].is_number(),"Gamepad look rates must be numeric.");settings.look_degrees_per_second[i]=rates[i].get<double>(); }
        for(const auto* name:{"trigger_press","trigger_release"})require(pad.at(name).is_number(),"Gamepad trigger thresholds must be numeric.");
        settings.trigger_press=pad.at("trigger_press").get<double>();settings.trigger_release=pad.at("trigger_release").get<double>();result.gamepad=settings;
    }
    try { validate_input_profile(result); }catch(const std::exception& e) { throw ProfileError(-32602,e.what()); }
    return result;
}
Json normalized_params(const Json& source) {
    require(source.is_object(),"Input transaction must be an object.");
    auto result=source;if(!result.contains("preview"))result["preview"]=false;
    fields(result,{"request_id","expected_revision","profile","preview"});
    (void)request_id(result.at("request_id"));(void)revision(result.at("expected_revision"));
    require(result.at("preview").is_boolean(),"Input preview must be boolean.");
    result["profile"]=profile_json(parse_profile(result.at("profile")));return result;
}
fs::path sidecar(const fs::path& path,const char* suffix) { return fs::path(path).concat(suffix); }
bool regular_or_missing(const fs::path& path) {
    std::error_code error;const auto status=fs::symlink_status(path,error);
    require(!error || error==std::errc::no_such_file_or_directory,"Cannot inspect input profile path.",-32070);
    require(!fs::is_symlink(status),"Input profile and sidecars cannot be symbolic links.",-32070);
    if(!fs::exists(status))return false;
    require(fs::is_regular_file(status),"Input profile and sidecars must be regular files.",-32070);
    require(fs::hard_link_count(path)==1,"Input profile and sidecars cannot have hard-link aliases.",-32070);
    return true;
}
void guard_paths(const fs::path& path,bool owns_lock=false) {
    const auto name=path.filename().u8string();
    require(name.ends_with(u8".poima-input.json"),"Input profile filename must end with .poima-input.json.");
    require(fs::is_directory(path.parent_path()),"Input profile parent directory must exist.",-32070);
    for(const auto* suffix:suffixes) {
#ifdef _WIN32
        // WriterLock owns an exclusive Windows handle. Opening another handle
        // to inspect link counts can fail sharing checks; share=0 also prevents
        // replacing this already-validated lock pathname until its release.
        if(owns_lock && std::string_view(suffix)==".lock")continue;
#else
        (void)owns_lock;
#endif
        (void)regular_or_missing(sidecar(path,suffix));
    }
}
std::string read_bytes(const fs::path& path) {
    require(regular_or_missing(path),"Input profile does not exist.",-32070);
    const auto size=fs::file_size(path);require(size<=max_bytes,"Input profile exceeds the 64 KiB limit.",-32070);
    std::ifstream file(path,std::ios::binary);require(bool(file),"Cannot open input profile.",-32070);
    std::string result(static_cast<std::size_t>(size),'\0');file.read(result.data(),static_cast<std::streamsize>(result.size()));
    require(file.gcount()==static_cast<std::streamsize>(result.size()) && file.peek()==std::char_traits<char>::eof() && !file.bad(),"Input profile changed size or failed while reading.",-32070);
    return result;
}
std::string profile_hash(const Json& profile) { return content_hash(profile.dump()); }
Json parse_document(const std::string& bytes) {
    try {
        std::vector<std::set<std::string>> keys;
        auto callback=[&](int depth,Json::parse_event_t event,Json& parsed) {
            require(depth<=16,"Input profile JSON exceeds the nesting limit.");
            if(event==Json::parse_event_t::object_start)keys.emplace_back();
            else if(event==Json::parse_event_t::key)require(!keys.empty() && keys.back().insert(parsed.get<std::string>()).second,"Duplicate input profile JSON field.");
            else if(event==Json::parse_event_t::object_end)keys.pop_back();
            return true;
        };
        auto doc=Json::parse(bytes,callback);fields(doc,{"format","revision","profile","receipts"});
        require(doc.at("format")=="poima.input.v1" || doc.at("format")=="poima.input.v2" ||
            doc.at("format")=="poima.input.v3" || doc.at("format")=="poima.input.v4",
            "Unsupported input profile format; no automatic migration was performed.");
        const auto current=revision(doc.at("revision"));doc["profile"]=profile_json(parse_profile(doc.at("profile")));
        require(doc.at("format")==profile_format(doc.at("profile")),"Input profile fields do not match its format.");
        const auto& receipts=doc.at("receipts");require(receipts.is_array() && receipts.size()==std::min<std::uint64_t>(current,max_receipts),"Invalid input profile receipt history.");
        std::set<std::string> requests;auto expected=current-receipts.size();
        for(const auto& receipt:receipts) {
            fields(receipt,{"params","result"});const auto params=normalized_params(receipt.at("params"));
            require(doc.at("format")==profile_format(params.at("profile")),"Input profile receipt history mixes formats.");
            require(params.at("preview")==false,"Preview requests cannot be persisted as receipts.");
            require(requests.insert(request_id(params.at("request_id"))).second,"Duplicate input profile receipt ID.");
            require(revision(params.at("expected_revision"))==expected,"Input profile receipt sequence is invalid.");
            const auto& result=receipt.at("result");fields(result,{"revision","previous_revision","changed","preview","persisted","replayed","content_hash","application"});
            require(revision(result.at("previous_revision"))==expected && revision(result.at("revision"))==++expected,"Input profile receipt revision is inconsistent.");
            require(result.at("changed").is_boolean() && result.at("preview")==false && result.at("persisted")==true && result.at("replayed")==false && result.at("application")=="next_play","Invalid input profile receipt metadata.");
            require(result.at("content_hash")==profile_hash(params.at("profile")),"Input profile receipt hash does not match its profile.");
        }
        if(!receipts.empty())require(doc.at("profile")==receipts.back().at("params").at("profile"),"Input profile differs from the latest committed receipt.");
        return doc;
    }catch(const std::exception& e) { throw ProfileError(-32070,std::string("Invalid input profile; existing bytes preserved: ")+e.what()); }
}
struct Document { bool persisted=false;std::string bytes;Json value; };
Document read_document(const fs::path& path) {
    Document doc;doc.persisted=regular_or_missing(path);
    if(doc.persisted) { doc.bytes=read_bytes(path);doc.value=parse_document(doc.bytes); }
    else doc.value={{"format","poima.input.v1"},{"revision",0},{"profile",profile_json(default_input_profile())},{"receipts",Json::array()}};
    return doc;
}
Json summary(const Document& doc) {
    return {{"format",doc.value.at("format")},{"profile",doc.value.at("profile")},{"revision",doc.value.at("revision")},{"persisted",doc.persisted},{"content_hash",profile_hash(doc.value.at("profile"))},{"application","next_play"}};
}
void unchanged(const fs::path& path,const Document& doc,bool owns_lock=false) {
    guard_paths(path,owns_lock);require(regular_or_missing(path)==doc.persisted && (!doc.persisted || read_bytes(path)==doc.bytes),"Input profile changed outside this transaction; inspect and retry.",-32009);
}
Json prepare_transaction(const Document& doc,const Json& params,bool& replayed) {
    for(const auto& receipt:doc.value.at("receipts"))if(receipt.at("params").at("request_id")==params.at("request_id")) {
        require(receipt.at("params")==params,"Input request ID reused with different parameters.",-32010);
        auto result=receipt.at("result");result["profile"]=receipt.at("params").at("profile");result["replayed"]=true;replayed=true;return result;
    }
    require(!doc.persisted || doc.value.at("format")==profile_format(params.at("profile")),"An existing input profile cannot change format through transact. Inspect the old profile and copy the explicitly converted full profile to a new destination path.");
    const auto current=revision(doc.value.at("revision"));require(revision(params.at("expected_revision"))==current,"Input profile revision conflict; inspect and retry.",-32009);
    require(current<max_revision,"Input profile revision limit reached.");const bool preview=params.at("preview").get<bool>();
    Json result={{"profile",params.at("profile")},{"revision",preview ? current : current+1},{"previous_revision",current},
        {"changed",params.at("profile")!=doc.value.at("profile")},{"preview",preview},{"persisted",!preview},{"replayed",false},
        {"content_hash",profile_hash(params.at("profile"))},{"application","next_play"}};
    if(preview)result["proposed_revision"]=current+1;
    return result;
}
template<class F> auto storage_errors(F&& work) -> decltype(work()) {
    try { return work(); }catch(const ProfileError&) { throw; }catch(const std::exception& e) { throw ProfileError(-32070,e.what()); }
}
}

const char* profile_format(const InputProfile& profile) noexcept {
    return select_format(profile.gamepad.has_value(),profile.actions.has_value(),profile.chords.has_value());
}
Json profile_json(const InputProfile& profile) {
    Json bindings=Json::object();for(std::size_t i=0;i<action_names.size();++i)bindings[action_names[i]]=profile.bindings[i];
    Json result={{"bindings",bindings},{"sensitivity_x",profile.sensitivity_x},{"sensitivity_y",profile.sensitivity_y},{"invert_x",profile.invert_x},{"invert_y",profile.invert_y}};
    if(profile.gamepad) {
        const auto& pad=*profile.gamepad;result["gamepad"]={{"move",stick_json(pad.move)},{"look",stick_json(pad.look)},
            {"look_degrees_per_second",pad.look_degrees_per_second},{"trigger_press",pad.trigger_press},{"trigger_release",pad.trigger_release}};
    }
    if(profile.actions)result["actions"]=*profile.actions;
    if(profile.chords) {
        result["chords"]=Json::object();
        for(const auto& [name,chords]:*profile.chords) {
            auto row=Json::array();
            for(auto chord:chords) {
                std::sort(chord.begin(),chord.end());
                row.push_back(std::move(chord));
            }
            result["chords"][name]=std::move(row);
        }
    }
    return result;
}
Json profile_schema() {
    Json bindings=Json::object();for(const auto* name:action_names)bindings[name]={{"type","array"},{"maxItems",4},{"uniqueItems",true},{"items",{{"type","string"},{"maxLength",32},{"description","Physical ID from input.describe controls with reserved:false."}}}};
    Json v1={{"type","object"},{"additionalProperties",false},{"required",{"bindings","sensitivity_x","sensitivity_y","invert_x","invert_y"}},
        {"properties",{{"bindings",{{"type","object"},{"additionalProperties",false},{"required",action_names},{"properties",bindings}}},
            {"sensitivity_x",{{"type","number"},{"minimum",0},{"maximum",10}}},{"sensitivity_y",{{"type","number"},{"minimum",0},{"maximum",10}}},
            {"invert_x",{{"type","boolean"}}},{"invert_y",{{"type","boolean"}}}}}};
    Json stick={{"type","object"},{"additionalProperties",false},{"required",{"stick","inner_deadzone","outer_deadzone","response","invert_x","invert_y"}},
        {"properties",{{"stick",{{"enum",{"none","left","right"}}}},
            {"inner_deadzone",{{"type","number"},{"minimum",0},{"exclusiveMaximum",1}}},{"outer_deadzone",{{"type","number"},{"exclusiveMinimum",0},{"maximum",1}}},
            {"response",{{"type","number"},{"minimum",.1},{"maximum",8}}},{"invert_x",{{"type","boolean"}}},{"invert_y",{{"type","boolean"}}}}},
        {"description","Radial stick shaping; inner_deadzone must be less than outer_deadzone. Distinct non-none sticks must drive move and look."}};
    Json gamepad={{"type","object"},{"additionalProperties",false},{"required",{"move","look","look_degrees_per_second","trigger_press","trigger_release"}},
        {"properties",{{"move",stick},{"look",stick},
            {"look_degrees_per_second",{{"type","array"},{"minItems",2},{"maxItems",2},{"items",{{"type","number"},{"minimum",0},{"maximum",1080}}}}},
            {"trigger_press",{{"type","number"},{"exclusiveMinimum",0},{"maximum",1}}},{"trigger_release",{{"type","number"},{"minimum",0},{"exclusiveMaximum",1}}}}},
        {"description","Gamepad enabled when its settings are present in v2 or v3 profiles. Trigger press must exceed trigger release to provide hysteresis."}};
    auto v2=v1;v2["required"].push_back("gamepad");v2["properties"]["gamepad"]=gamepad;
    for(const auto* name:action_names) {
        v1["properties"]["bindings"]["properties"][name]["items"]["pattern"]="^(key|mouse)\\.";
        v2["properties"]["bindings"]["properties"][name]["items"]["pattern"]="^(key|mouse|gamepad)\\.";
    }
    auto v3=v1,v3_pad=v2;
    Json named={{"type","object"},{"maxProperties",input_action_limit},
        {"propertyNames",{{"type","string"},{"minLength",1},{"maxLength",64},{"pattern","^[a-z][a-z0-9_.-]*$"}}},
        {"additionalProperties",{{"type","array"},{"maxItems",4},{"uniqueItems",true},
            {"items",{{"type","string"},{"maxLength",32},{"pattern","^(key|mouse)\\."},
                {"description","Non-reserved catalog control; controls are unique across all legacy and named actions."}}}}}};
    v3["required"].push_back("actions");v3["properties"]["actions"]=named;
    named["additionalProperties"]["items"]["pattern"]="^(key|mouse|gamepad)\\.";
    v3_pad["required"].push_back("actions");v3_pad["properties"]["actions"]=named;
    const Json chord={{"type","array"},{"minItems",2},{"maxItems",input_chord_max_keys},{"uniqueItems",true},
        {"items",{{"type","string"},{"maxLength",32},{"pattern","^key\\."}}},
        {"description","One non-modifier key and one to three physical Ctrl, Shift, Alt or Meta keys. Modifier keys may be shared by chords. Single bindings and chord trigger keys may not be shared."}};
    const Json chord_rows={{"type","object"},{"maxProperties",input_action_limit},{"propertyNames",named.at("propertyNames")},
        {"additionalProperties",{{"type","array"},{"maxItems",4},{"uniqueItems",true},{"items",chord}}},
        {"description","Rows augment declared actions. The combined number of single and chord alternatives per action may not exceed four."}};
    auto v4=v3,v4_pad=v3_pad;
    v4["required"].push_back("chords");v4["properties"]["chords"]=chord_rows;
    v4_pad["required"].push_back("chords");v4_pad["properties"]["chords"]=chord_rows;
    v4_pad["properties"]["gamepad"]["description"]="Optional in v4 profiles. Trigger press must exceed trigger release to provide hysteresis.";
    return {{"anyOf",{v1,v2,v3,v3_pad,v4,v4_pad}}};
}
Json describe() {
    Json controls=Json::array(),reserved=Json::array();for(const auto& control:input_controls()) {
        controls.push_back({{"id",control.id},{"label",control.label},{"device",control.kind==InputControlKind::keyboard ? "keyboard" : control.kind==InputControlKind::mouse ? "mouse" : "gamepad"},{"code",control.code},{"reserved",control.reserved}});
        if(control.reserved)reserved.push_back(control.id);
    }
    return {{"format","poima.input.v1"},{"supported_formats",{"poima.input.v1","poima.input.v2","poima.input.v3","poima.input.v4"}},{"profile_schema",profile_schema()},{"actions",action_names},
        {"named_actions",{{"max_actions",input_action_limit},{"max_name_length",64},{"name_pattern","^[a-z][a-z0-9_.-]*$"},{"states",{"held","pressed","released"}},{"default_bindings",false}}},
        {"keyboard_chords",{{"format","poima.input.v4"},{"min_keys",2},{"max_keys",input_chord_max_keys},
            {"activation","All keys held, in any press order. A chord joins the same held and edge aggregation as a single alternative."},
            {"key_order","Chord members are sorted by control ID in canonical profile JSON."}}},
        {"controls",controls},{"reserved_controls",reserved},
        {"defaults",profile_json(default_input_profile())},{"gamepad_defaults",profile_json(default_gamepad_input_profile())},{"application","next_play"},{"sensitivity_units","degrees per relative mouse count"},
        {"gamepad_units",{{"look_degrees_per_second","[yaw,pitch] degrees per second at full stick deflection"},{"deadzones","normalized radial stick magnitude"},{"response","dimensionless exponent after deadzone rescaling"},{"trigger_thresholds","normalized trigger position from 0 to 1; press must exceed release"}}},
        {"binding_policy","Zero to four alternatives per action. Single bindings are unique and cannot share keys with chords. Chords can share modifier keys. Keyboard IDs identify physical keys. Mouse buttons use SDL numbering (middle=2, right=3). Gamepad controls require gamepad settings. A chords object selects v4; otherwise an actions object selects v3, and omission preserves v1/v2."},
        {"revision_policy","Every accepted non-preview set increments the revision, including unchanged values. Preview does not write. The latest 32 successful request receipts survive restart."},
        {"content_hash_scope","SHA256 of canonical compact profile JSON; excludes revision and receipts."},
        {"conversion_policy","Existing files cannot change format through transact. Inspect the old profile, explicitly construct a complete target-format profile and transact to a new destination path. The original file and receipts remain intact; there is no automatic migration."},
        {"persistence",{{"filename_suffix",".poima-input.json"},{"max_bytes",max_bytes},{"max_receipts",max_receipts},{"backup_suffix",".previous"},{"automatic_recovery",false}}}};
}
Json inspect(const fs::path& logical_path) {
    return storage_errors([&]() -> Json {
        const auto path=project_detail::project_io_path(logical_path);
        guard_paths(path);if(!regular_or_missing(path))return summary(read_document(path));
        world_detail::WriterLock lock(sidecar(path,".lock"));guard_paths(path,true);return summary(read_document(path));
    });
}
Loaded load(const fs::path& logical_path) {
    return storage_errors([&]() -> Loaded {
        const auto path=project_detail::project_io_path(logical_path);
        guard_paths(path);require(regular_or_missing(path),"Requested input profile does not exist.",-32070);
        world_detail::WriterLock lock(sidecar(path,".lock"));guard_paths(path,true);const auto doc=read_document(path);
        require(doc.persisted,"Requested input profile disappeared.",-32070);
        return {parse_profile(doc.value.at("profile")),revision(doc.value.at("revision")),profile_hash(doc.value.at("profile")),doc.value.at("format").get<std::string>()};
    });
}
// Packaged settings are immutable inputs. Validate the same file and format
// contracts without creating or opening any writer-lock sidecar.
Loaded load_read_only(const fs::path& logical_path) {
    std::string bytes;
    return load_read_only(logical_path, bytes);
}
Loaded load_read_only(const fs::path& logical_path, std::string& validated_bytes) {
    return storage_errors([&]() -> Loaded {
        const auto path=project_detail::project_io_path(logical_path);
        guard_paths(path);auto doc=read_document(path);
        require(doc.persisted,"Requested input profile does not exist.",-32070);
        Loaded loaded={parse_profile(doc.value.at("profile")),revision(doc.value.at("revision")),profile_hash(doc.value.at("profile")),doc.value.at("format").get<std::string>()};
        validated_bytes=std::move(doc.bytes);
        return loaded;
    });
}
Json inspect_read_only(const fs::path& logical_path) {
    return storage_errors([&]() -> Json {
        const auto path=project_detail::project_io_path(logical_path);
        guard_paths(path);return summary(read_document(path));
    });
}
Json transact(const fs::path& logical_path,const Json& source) {
    return storage_errors([&]() -> Json {
        const auto path=project_detail::project_io_path(logical_path);
        const auto params=normalized_params(source);guard_paths(path);
        if(params.at("preview").get<bool>()) {
            const auto doc=read_document(path);bool replayed=false;auto result=prepare_transaction(doc,params,replayed);unchanged(path,doc);return result;
        }
        world_detail::WriterLock lock(sidecar(path,".lock"));guard_paths(path,true);const auto doc=read_document(path);
        bool replayed=false;auto result=prepare_transaction(doc,params,replayed);if(replayed)return result;
        auto candidate=doc.value;candidate["profile"]=params.at("profile");candidate["format"]=profile_format(params.at("profile"));candidate["revision"]=result.at("revision");
        auto saved_result=result;saved_result.erase("profile");auto& receipts=candidate["receipts"];
        if(receipts.size()==max_receipts)receipts.erase(receipts.begin());
        receipts.push_back({{"params",params},{"result",saved_result}});
        // Compact JSON leaves room for 32 receipts even with four long control IDs per action.
        const auto bytes=candidate.dump()+'\n';require(bytes.size()<=max_bytes,"Input profile and receipts would exceed 64 KiB.");
        unchanged(path,doc,true);world_detail::write_flushed(sidecar(path,".pending"),bytes);unchanged(path,doc,true);
        if(doc.persisted) {
            world_detail::write_flushed(sidecar(path,".previous.pending"),doc.bytes);unchanged(path,doc,true);
            world_detail::replace_file(sidecar(path,".previous.pending"),sidecar(path,".previous"));
        }
        unchanged(path,doc,true);world_detail::replace_file(sidecar(path,".pending"),path);return result;
    });
}
}
