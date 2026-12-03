// SPDX-License-Identifier: Apache-2.0
#include "development_service.hpp"
#include "development_diagnostics.hpp"
#include "game_verification_observers.hpp"
#include "poima/project.hpp"
#include <algorithm>
#include <cctype>
#include <ctime>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif
namespace poima::development {
namespace {
using Json=nlohmann::json;
void need(bool value,const std::string& message,int code=-32602) { if(!value)throw ServiceError(code,message); }
void fields(const Json& p,std::initializer_list<const char*> allowed,std::initializer_list<const char*> required={}) {
    need(p.is_object(),"Expected development parameters.");
    for(const auto& [name,value]:p.items()) { (void)value;need(std::find(allowed.begin(),allowed.end(),name)!=allowed.end(),"Unknown development parameter: "+name); }
    for(const auto* name:required)need(p.contains(name),"Missing development parameter: "+std::string(name));
}
std::string text(const Json& value,std::size_t max=4096) {
    need(value.is_string(),"Expected a string.");auto result=value.get<std::string>();
    need(!result.empty() && result.size()<=max && result.find('\0')==std::string::npos,"Invalid development string.");return result;
}
std::filesystem::path absolute(const Json& value) {
    const auto raw=text(value);auto result=std::filesystem::path(std::u8string(raw.begin(),raw.end()));need(result.is_absolute(),"Development paths must be absolute.");return result;
}
std::string utf8(const std::filesystem::path& value) { const auto s=value.u8string();return std::string(reinterpret_cast<const char*>(s.data()),s.size()); }
namespace fs=std::filesystem;
std::string lower_extension(const fs::path& path) {
    auto extension=utf8(path.extension());
    std::transform(extension.begin(),extension.end(),extension.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});
    return extension;
}
bool project_manifest_extension(const std::string& extension) {
    return extension==".poimaproject" || extension==".json";
}
bool within(const fs::path& child,const fs::path& root) {
    auto a=child.begin(),b=root.begin();
    for(;b!=root.end();++a,++b) {
        if(a==child.end())return false;
#ifdef _WIN32
        if(CompareStringOrdinal(a->c_str(),-1,b->c_str(),-1,TRUE)!=CSTR_EQUAL)return false;
#else
        if(*a!=*b)return false;
#endif
    }
    return true;
}
const Profile* precompiled_scope(const std::map<std::string,Profile>& profiles,const fs::path& requested) {
    if(requested.empty())return nullptr;
    const auto path=requested.lexically_normal();
    const Profile* closest=nullptr;
    for(const auto& [name,profile]:profiles) {
        (void)name;
        if(!within(path,profile.project_root))continue;
        if(!closest || (within(profile.project_root,closest->project_root) &&
            (!within(closest->project_root,profile.project_root) || profile.precompiled_only)))closest=&profile;
    }
    return closest && closest->precompiled_only ? closest : nullptr;
}
bool overlap(const fs::path& a,const fs::path& b) {return within(a,b) || within(b,a);}
void checked_components(const fs::path& path) {
    auto current=path.root_path();
    for(const auto& part:path.relative_path()) {
        current/=part;std::error_code error;const auto status=fs::symlink_status(current,error);
        need(!error || error==std::errc::no_such_file_or_directory,"Cannot inspect development path.");
        need(!fs::is_symlink(status),"Development paths cannot contain symlinks.");
#ifdef _WIN32
        const auto attributes=GetFileAttributesW(current.c_str());
        need(attributes==INVALID_FILE_ATTRIBUTES || !(attributes&FILE_ATTRIBUTE_REPARSE_POINT),"Development paths cannot contain reparse points.");
#endif
        need(status.type()==fs::file_type::not_found || fs::is_directory(status) || current==path,
             "Development path has a nondirectory parent.");
    }
}
void configured_path(const fs::path& path,bool directory) {
    need(path.is_absolute() && path.native().find(fs::path::value_type{})==fs::path::string_type::npos,"Profile paths must be absolute and NUL-free.");
    checked_components(path);
    need(directory ? fs::is_directory(path):fs::is_regular_file(path),"Profile requires an existing directory or tool file.");
    need(fs::canonical(path)==path.lexically_normal(),"Profile paths must be canonical.");
}
std::string relative(const Json& value) {
    const auto name=text(value,1024);need(name.find('\\')==std::string::npos && name.find(':')==std::string::npos,"Use relative portable paths.");
    const fs::path path(std::u8string(name.begin(),name.end()));need(!path.is_absolute() && !path.has_root_path(),"Development project/output must be relative.");
    for(const auto& part:path) {
        need(!part.empty() && part!="." && part!="..","Development paths cannot contain dot or empty components.");
        const auto component=utf8(part);
        need(component.back()!='.' && component.back()!=' ' && component.find_first_of("<>\"|?*")==std::string::npos &&
             std::none_of(component.begin(),component.end(),[](unsigned char c){return c<32 || c==127;}),"Invalid portable development path component.");
        auto base=component.substr(0,component.find('.'));std::transform(base.begin(),base.end(),base.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});
        need(base!="con" && base!="prn" && base!="aux" && base!="nul" && base!="conin$" && base!="conout$" &&
            !(base.size()==4 && (base.starts_with("com") || base.starts_with("lpt")) && base[3]>='1' && base[3]<='9'),"Reserved development path component.");
    }
    need(name.back()!='/' && name.find("//")==std::string::npos,"Invalid relative development path.");
    return name;
}
fs::path contained(const fs::path& root,const std::string& name,bool file) {
    const auto path=(root/fs::path(std::u8string(name.begin(),name.end()))).lexically_normal();
    need(within(path,root) && path!=root,"Development path escapes its configured root.");checked_components(path);
    if(file)need(fs::is_regular_file(path),"Development project file must exist.");
    return path;
}
bool ascii_name(const std::string& value) {
    return !value.empty() && value.size()<=64 && std::all_of(value.begin(),value.end(),[](char c) {
        return (c>='a' && c<='z') || (c>='A' && c<='Z') || (c>='0' && c<='9') || c=='_' || c=='-';
    });
}
bool game_type(const std::string& value) {
    bool first=true;
    for(char c:value) {
        if(c=='.' || c=='+') {if(first)return false;first=true;continue;}
        const bool letter=(c>='A' && c<='Z') || (c>='a' && c<='z') || c=='_';
        if(!letter && (first || c<'0' || c>'9'))return false;
        first=false;
    }
    return !first;
}
std::string candidate_name(const std::string& id) {
    const auto now=std::chrono::system_clock::now();
    const auto second=std::chrono::floor<std::chrono::seconds>(now);
    const auto time=std::chrono::system_clock::to_time_t(second);
    std::tm utc{};
#ifdef _WIN32
    need(gmtime_s(&utc,&time)==0,"Could not read the UTC timestamp.");
#else
    need(gmtime_r(&time,&utc)!=nullptr,"Could not read the UTC timestamp.");
#endif
    char text[24]{};
    need(std::strftime(text,sizeof(text),"%Y%m%d-%H%M%S",&utc)>0,"Could not format the candidate timestamp.");
    const auto milliseconds=std::chrono::duration_cast<std::chrono::milliseconds>(now-second).count();
    return std::string(text)+std::to_string(1000+milliseconds).substr(1)+"-"+id.substr(0,8);
}
std::string verified_result(const std::string& value,std::size_t limit=65536) {
    need(!value.empty() && value.size()<=limit,limit==65536 ? "Development verifier must return 1..65536 bytes of JSON.":"Project operation must return 1..4194304 bytes of JSON.");
    std::vector<std::set<std::string>> keys;
    Json parsed;
    try {
        parsed=Json::parse(value,[&](int depth,Json::parse_event_t event,Json& item) {
            need(depth<=16,"Development verification result exceeds 16 nesting levels.");
            if(event==Json::parse_event_t::object_start)keys.emplace_back();
            else if(event==Json::parse_event_t::key)need(!keys.empty() && keys.back().insert(item.get<std::string>()).second,"Duplicate development verification result key.");
            else if(event==Json::parse_event_t::object_end)keys.pop_back();
            return true;
        });
    }catch(const std::exception&) {throw ServiceError(-32602,"Development verifier returned invalid, duplicate or excessively nested JSON.");}
    need(parsed.is_object() && !parsed.empty(),"Development verifier must return a nonempty JSON object.");
    return parsed.dump();
}
std::string request_id(const Json& value) {
    auto result=text(value,32);need(result.size()==32 && std::all_of(result.begin(),result.end(),[](char c){return (c>='0' && c<='9') || (c>='a' && c<='f');}),"Request ID needs 32 lowercase hex characters.");return result;
}
std::string digest(const Json& value) {
    auto result=text(value,64);need(result.size()==64 && std::all_of(result.begin(),result.end(),[](char c){return (c>='0' && c<='9') || (c>='a' && c<='f');}),"Expected SHA-256 needs 64 lowercase hex characters.");return result;
}
JobId job_id(const Json& value) {
    need(value.is_number_integer() && value>0 && value<=9007199254740991LL,"Invalid development job ID.");return value.get<JobId>();
}
Json safe_diagnostic(const std::string& value) {
    // Tool output is bytes, not necessarily UTF-8. Retained tails can also begin
    // inside a multibyte character; replacement keeps status JSON deliverable.
    return Json::parse(Json(value).dump(-1,' ',false,Json::error_handler_t::replace));
}
Json status(const Status& value,bool diagnostics,bool include_error=false) {
    Json result={{"job_id",value.id},{"state",state_name(value.state)},{"terminal",terminal(value.state)},
        {"exit_code",value.exit_code ? Json(*value.exit_code):Json(nullptr)},{"elapsed_ms",value.elapsed.count()},
        {"cancellation_requested",value.cancellation_requested},{"stdout_bytes",value.output_bytes},{"stderr_bytes",value.error_bytes},
        {"stdout_truncated",value.output_truncated},{"stderr_truncated",value.error_truncated}};
    result["result"]=nullptr;
    if(value.state==State::succeeded && !value.result.empty()) {
        auto verified=Json::parse(value.result,nullptr,false);if(!verified.is_discarded())result["result"]=std::move(verified);
    }
    if(diagnostics) { result["stdout"]=safe_diagnostic(value.standard_output);result["stderr"]=safe_diagnostic(value.standard_error); }
    if(diagnostics || include_error)result["error"]=safe_diagnostic(value.error);
    if(value.compiler_server) {
        const auto& server=*value.compiler_server;
        Json selected={{"session_reused",server.session_reused},
            {"compiler_server_used",server.compiler_server_used ? Json(*server.compiler_server_used):Json(nullptr)},
            {"pipe_name",safe_diagnostic(server.pipe_name)},{"process_id",server.process_id},
            {"creation_filetime",server.creation_filetime},{"request_id",safe_diagnostic(server.request_id)},
            {"proof_reason",safe_diagnostic(server.proof_reason)},
            {"named_environment_entries",server.named_environment_entries},
            {"excluded_drive_pseudoentries",server.excluded_drive_pseudoentries},
            {"log_segment_truncated",server.log_segment_truncated},{"retirement",nullptr},
            {"diagnostics",{{"stdout_bytes",server.diagnostics.output_bytes},{"stderr_bytes",server.diagnostics.error_bytes},
                {"stdout_truncated",server.diagnostics.output_truncated},{"stderr_truncated",server.diagnostics.error_truncated}}}};
        if(diagnostics) {
            selected["log_segment"]=safe_diagnostic(server.log_segment);
            selected["diagnostics"]["stdout"]=safe_diagnostic(server.diagnostics.standard_output);
            selected["diagnostics"]["stderr"]=safe_diagnostic(server.diagnostics.standard_error);
        }
        if(server.retirement) {
            const auto& retired=*server.retirement;
            selected["retirement"]={{"cleanup_verified",retired.cleanup_verified},{"forced",retired.forced},
                {"server_exit_code",retired.server_exit_code ? Json(*retired.server_exit_code):Json(nullptr)},
                {"active_processes",retired.active_processes},{"terminated_processes",retired.terminated_processes},
                {"error",safe_diagnostic(retired.error)}};
        }
        result["compiler_server"]=std::move(selected);
    }
    return result;
}
Json process_observation(const std::optional<ProcessObservation>& observed) {
    if(!observed)return nullptr;
    const auto& value=*observed;
    const auto number=[](const auto& item)->Json {return item ? Json(*item):Json(nullptr);};
    const auto accounting=[](const std::optional<ProcessGroupAccounting>& item)->Json {
        if(!item)return nullptr;
        return Json{{"total_processes",item->total_processes},{"active_processes",item->active_processes},{"total_terminated_processes",item->total_terminated_processes}};
    };
    Json termination=nullptr;
    if(value.termination) {
        const auto& item=*value.termination;const char* kind="posix_other";
        switch(item.kind) {
            case ProcessTerminationKind::windows_exit:kind="windows_exit";break;
            case ProcessTerminationKind::posix_exit:kind="posix_exit";break;
            case ProcessTerminationKind::posix_signal:kind="posix_signal";break;
            case ProcessTerminationKind::posix_other:break;
        }
        termination={{"kind",kind},{"windows_exit_code",number(item.windows_exit_code)},{"posix_wait_status",number(item.posix_wait_status)},
            {"exit_status",number(item.exit_status)},{"signal",number(item.signal)},{"core_dumped",number(item.core_dumped)}};
    }
    Json requests=Json::array();
    for(std::size_t index=0;index<value.cleanup_count && index<value.cleanup_requests.size();++index) {
        const auto& item=value.cleanup_requests[index];const char* action="posix_group_kill";const char* reason="completion";
        switch(item.action) {
            case ProcessCleanupAction::windows_job_terminate:action="windows_job_terminate";break;
            case ProcessCleanupAction::windows_process_terminate:action="windows_process_terminate";break;
            case ProcessCleanupAction::windows_job_close:action="windows_job_close";break;
            case ProcessCleanupAction::posix_group_kill:break;
        }
        switch(item.reason) {
            case ProcessCleanupReason::cancelled:reason="cancelled";break;
            case ProcessCleanupReason::timed_out:reason="timed_out";break;
            case ProcessCleanupReason::worker_failure:reason="worker_failure";break;
            case ProcessCleanupReason::completion:break;
        }
        requests.push_back({{"action",action},{"reason",reason},{"succeeded",number(item.succeeded)},
            {"error_code",number(item.error_code)},{"before",accounting(item.before)},{"after",accounting(item.after)}});
    }
    return Json{{"version",1},{"platform",value.platform==ProcessPlatform::windows?"windows":"posix"},
        {"launched",value.launched},{"leader_pid",number(value.leader_pid)},{"group_assigned",number(value.group_assigned)},
        {"leader_exit_observed",value.leader_exit_observed},{"leader_reaped",number(value.leader_reaped)},{"termination",termination},
        {"final_group_accounting",accounting(value.final_group_accounting)},
        {"cleanup",{{"requests",requests},{"requests_overflow",value.cleanup_requests_overflow},{"finished",value.cleanup_finished}}}};
}
Json object(Json properties,Json required=Json::array()) { return {{"type","object"},{"properties",properties},{"required",required},{"additionalProperties",false}}; }
}
void Service::configure(std::vector<Profile> profiles) {
    need(!configured_ && used_requests_.empty(),"Development profiles can be configured once before any accepted job.",-32090);
    need(profiles.size()<=16,"At most 16 development profiles are allowed.");
    std::map<std::string,Profile> selected;
    for(auto& profile:profiles) {
        need(ascii_name(profile.name),"Profile name must contain 1..64 ASCII letters, digits, '_' or '-'.");
        need(profile.fingerprint.size()==64 && std::all_of(profile.fingerprint.begin(),profile.fingerprint.end(),[](char c){return (c>='0' && c<='9') || (c>='a' && c<='f');}),"Profile fingerprint requires 64 lowercase hex characters.");
        need(profile.target_rid=="win-x64" || profile.target_rid=="linux-x64","Unsupported profile target RID.");
        const bool publish=bool(profile.verify_publish),export_game=bool(profile.verify_export);
        need(!profile.precompiled_only || (export_game && !publish && !profile.adopt_gameplay && !profile.gameplay_source),
            "Precompiled development profiles only export and verify projects.");
        need(publish || export_game || profile.inspect_project || profile.adopt_gameplay,"Profile needs an enabled operation and its native verifier.");
        need(!publish || (!profile.python.empty() && !profile.publisher.empty() && !profile.dotnet.empty()),"Publish profile requires Python, publisher and .NET tools.");
        need(!export_game || (!profile.exporter.empty() && !profile.runtime_root.empty()),"Export profile requires exporter and runtime roots.");
        configured_path(profile.project_root,true);configured_path(profile.output_root,true);
        if(!profile.runtime_root.empty())configured_path(profile.runtime_root,true);
        for(const auto* path:{&profile.python,&profile.publisher,&profile.dotnet,&profile.exporter})if(!path->empty())configured_path(*path,false);
        const bool installed=!profile.authoring_pack.empty();
        need(installed==!profile.authoring_manifest_sha256.empty(),"Authoring pack directory and manifest guard must be configured together.");
        if(installed) {
            need(publish,"An authoring pack requires an enabled publish operation.");configured_path(profile.authoring_pack,true);
            need(profile.authoring_manifest_sha256.size()==64 && std::all_of(profile.authoring_manifest_sha256.begin(),profile.authoring_manifest_sha256.end(),[](char c){return (c>='0' && c<='9') || (c>='a' && c<='f');}),"Authoring pack manifest guard requires lowercase SHA256.");
            need(profile.publisher==profile.authoring_pack/"tools/publish_native_gameplay.py","Publisher must select the inventoried authoring pack resource.");
            need(!overlap(profile.output_root,profile.authoring_pack),"Profile output root overlaps its authoring pack.");
        }
        need(!overlap(profile.output_root,profile.project_root) && (profile.runtime_root.empty() || !overlap(profile.output_root,profile.runtime_root)),"Profile output root overlaps its inputs.");
        for(const auto* path:{&profile.python,&profile.publisher,&profile.dotnet,&profile.exporter})
            if(!path->empty())need(!overlap(profile.output_root,path->parent_path()),"Profile output root overlaps tools or publisher resources.");
        if(publish || export_game) {
            Request validation;validation.executable=publish ? profile.python:profile.exporter;validation.working_directory=profile.project_root;validation.environment=profile.environment;
            try {validate_request(validation);}catch(const std::exception& error) {throw ServiceError(-32602,error.what());}
        }
        need(!selected.contains(profile.name),"Duplicate development profile name.");selected.emplace(profile.name,std::move(profile));
    }
    // An output root cannot write into another configured profile's authority.
    for(const auto& [unused,a]:selected)for(const auto& [also_unused,b]:selected) {
        (void)unused;(void)also_unused;
        need(!overlap(a.output_root,b.project_root) && (b.runtime_root.empty() || !overlap(a.output_root,b.runtime_root)),"Profile output root overlaps configured inputs.");
        need(b.authoring_pack.empty() || !overlap(a.output_root,b.authoring_pack),"Profile output root overlaps a configured authoring pack.");
        for(const auto* tool:{&b.python,&b.publisher,&b.dotnet,&b.exporter})if(!tool->empty())
            need(!overlap(a.output_root,tool->parent_path()),"Profile output root overlaps configured tools.");
    }
    profiles_=std::move(selected);configured_=true;
}
Json Service::dispatch(const std::string& method,const Json& p,const fs::path& owned_world) {
    const auto* owned_precompiled=precompiled_scope(profiles_,owned_world);
    const auto require_gameplay_tools=[&](const fs::path& target={}) {
        need(!owned_precompiled && !precompiled_scope(profiles_,target),
            "C# gameplay authoring requires a build tools profile. Use Set up gameplay builds in Creator.",-32004);
    };
    if(method=="development.profiles") {
        fields(p,{});Json result=Json::array();
        for(const auto& [name,profile]:profiles_) {
            if(owned_precompiled && (!profile.precompiled_only ||
                !within(profile.project_root,owned_precompiled->project_root) ||
                !within(owned_precompiled->project_root,profile.project_root)))continue;
            Json item={{"name",name},{"fingerprint",profile.fingerprint},{"target_rid",profile.target_rid},{"publish",bool(profile.verify_publish)},{"export",bool(profile.verify_export)}};
            if(profile.precompiled_only)item["precompiled_only"]=true;
            if(profile.inspect_project || profile.adopt_gameplay)item.update({{"project_inspect",bool(profile.inspect_project)},{"gameplay_adopt",bool(profile.adopt_gameplay)}});
            if(profile.gameplay_source && !owned_world.empty())item["gameplay_source"]=true;
            if(profile.verification_suite && !owned_world.empty())item["verification_suite"]=true;
            if(profile.verify_checks && !owned_world.empty())item["verify"]=true;
            if(profile.build_candidate && !owned_world.empty())item["candidate"]=true;
            result.push_back(std::move(item));
        }
        return {{"profiles",result}};
    }
    if(method=="project.package.list") {
        fields(p,{});
        return Json::parse(list_project_source_packages().json).at("result");
    }
    if(method=="project.configure") {
        fields(p,{"profile","project","expected_project_sha256","patch"},
            {"profile","project","expected_project_sha256","patch"});
        const auto selected=profiles_.find(text(p.at("profile"),64));
        need(selected!=profiles_.end() && !owned_world.empty() && bool(selected->second.inspect_project),
            "Project configuration requires a configured project owner.",-32004);
        const auto& profile=selected->second;
        if(owned_precompiled)need(profile.precompiled_only &&
            within(profile.project_root,owned_precompiled->project_root) &&
            within(owned_precompiled->project_root,profile.project_root),
            "Development profile is unavailable.",-32004);
        const auto manifest=contained(profile.project_root,relative(p.at("project")),true);
        need(project_manifest_extension(lower_extension(manifest)),"Configuration expects a project manifest.");
        if(jobs_)for(const auto& job:jobs_->list())
            need(terminal(job.state),"Wait for current development jobs before configuring the project.",-32009);
        const auto& patch=p.at("patch");
        fields(patch,{"input_profile"},{"input_profile"});
        if(!patch.at("input_profile").is_null())(void)relative(patch.at("input_profile"));
        const auto reply=configure_owned_project_input(utf8(manifest),utf8(owned_world),
            patch.dump(),digest(p.at("expected_project_sha256")));
        const auto receipt=Json::parse(reply.json);
        if(reply.exit_code!=0) {
            const auto& diagnostic=receipt.at("diagnostics").at(0);
            throw ServiceError(diagnostic.at("error_code").get<int>(),diagnostic.at("message").get<std::string>());
        }
        return receipt.at("result");
    }
    if(method=="project.package.install") {
        fields(p,{"profile","project","package","expected_package_sha256","expected_project_sha256","expected_revision"},
            {"profile","project","package","expected_package_sha256","expected_project_sha256","expected_revision"});
        const auto selected=profiles_.find(text(p.at("profile"),64));
        need(selected!=profiles_.end() && !owned_world.empty() &&
            (selected->second.precompiled_only || bool(selected->second.gameplay_source)),
            "Source package installation requires a configured project owner.",-32004);
        const auto manifest=contained(selected->second.project_root,relative(p.at("project")),true);
        if(!selected->second.precompiled_only)require_gameplay_tools(manifest);
        need(project_manifest_extension(lower_extension(manifest)),"Package installation expects a project manifest.");
        if(jobs_)for(const auto& job:jobs_->list())
            need(terminal(job.state),"Wait for the current development jobs before installing project source.",-32009);
        auto request=p;
        request.erase("profile");request.erase("project");
        const auto reply=install_project_source_package(utf8(manifest),utf8(owned_world),request.dump());
        const auto receipt=Json::parse(reply.json);
        if(reply.exit_code!=0) {
            const auto& diagnostic=receipt.at("diagnostics").at(0);
            throw ServiceError(diagnostic.at("error_code").get<int>(),diagnostic.at("message").get<std::string>());
        }
        return receipt.at("result");
    }
    const bool verification=method=="project.verification.read" || method=="project.verification.write";
    if(verification || method=="project.source.read" || method=="project.source.write") {
        const bool write=method.ends_with(".write");
        if(!verification)require_gameplay_tools();
        if(verification) {
            if(write)fields(p,{"profile","project","expected_sha256","text"},{"profile","project","expected_sha256","text"});
            else fields(p,{"profile","project"},{"profile","project"});
        } else {
            if(write)fields(p,{"profile","project","path","expected_sha256","text"},{"profile","project","path","expected_sha256","text"});
            else fields(p,{"profile","project","path"},{"profile","project","path"});
        }
        const auto selected=profiles_.find(text(p.at("profile"),64));
        need(selected!=profiles_.end() && !owned_world.empty(),"Project file access requires a configured project owner.",-32004);
        const auto& profile=selected->second;
        const auto& edit_file=verification ? profile.verification_suite : profile.gameplay_source;
        need(bool(edit_file),"This profile does not provide the selected project file operation.",-32004);
        const auto manifest=contained(profile.project_root,relative(p.at("project")),true);
        if(!verification)require_gameplay_tools(manifest);
        need(project_manifest_extension(lower_extension(manifest)),"File access expects a project manifest.");
        Json request=Json::object();
        if(!verification)request["path"]=relative(p.at("path"));
        if(write) {
            const auto& guard=p.at("expected_sha256");
            if(!guard.is_null())(void)digest(guard);
            const auto& replacement=p.at("text");
            const std::size_t limit=verification ? 1024*1024 : 128*1024;
            need(replacement.is_string() && replacement.get_ref<const std::string&>().size()<=limit,"Replacement must be text within the authoring byte limit.");
            if(jobs_)for(const auto& job:jobs_->list())
                need(terminal(job.state),"Wait for the current development jobs before editing project files.",-32009);
            request["expected_sha256"]=guard;
            request["text"]=replacement;
        }
        return Json::parse(verified_result(edit_file(manifest,owned_world,request.dump()),4ULL*1024*1024));
    }
    if(method=="project.inspect" || method=="project.gameplay.adopt") {
        const bool adopt=method=="project.gameplay.adopt";
        if(adopt)require_gameplay_tools();
        if(adopt)fields(p,{"profile","project","artifact","request_id","expected_project_sha256","expected_artifact_sha256","values"},
                         {"profile","project","artifact","request_id","expected_project_sha256","expected_artifact_sha256"});
        else fields(p,{"profile","project"},{"profile","project"});
        const auto name=text(p.at("profile"),64);need(ascii_name(name),"Invalid development profile name.");
        const auto project_name=relative(p.at("project"));Json request;
        std::string artifact_name;
        if(adopt) {
            artifact_name=relative(p.at("artifact"));request={{"request_id",request_id(p.at("request_id"))},
                {"expected_project_sha256",digest(p.at("expected_project_sha256"))},{"expected_artifact_sha256",digest(p.at("expected_artifact_sha256"))}};
            if(p.contains("values")) {need(p.at("values").is_object(),"Gameplay values must be an object.");request["values"]=p.at("values");}
            need(request.dump().size()<=65536,"Project adoption request exceeds 65536 bytes.");
        }
        const auto selected=profiles_.find(name);need(selected!=profiles_.end(),"Development profile is unavailable.",-32004);const auto& profile=selected->second;
        need(adopt ? bool(profile.adopt_gameplay):bool(profile.inspect_project),"Development profile does not enable this project operation.",-32004);
        const auto project=contained(profile.project_root,project_name,true);
        if(adopt)require_gameplay_tools(project);
        need(project_manifest_extension(lower_extension(project)),"Project inspection/adoption expects a .poimaproject or .json manifest.");
        std::string result;
        try {
            if(adopt) {
                // Completed core-journal retries may outlive the source artifact.
                // Confine its selector without requiring the file to still exist.
                const auto artifact=contained(profile.output_root,artifact_name,false);need(artifact.extension()==".json","Gameplay adoption expects a JSON descriptor.");
                result=profile.adopt_gameplay(project,artifact,request.dump());
            } else result=profile.inspect_project(project);
        } catch(const ServiceError&) {throw;}
        catch(const std::exception& error) {throw ServiceError(-32091,safe_diagnostic(std::string(error.what()).substr(0,4096)).get<std::string>());}
        return Json::parse(verified_result(result,4ULL*1024*1024));
    }
    if(method=="project.candidate.retain") {
        fields(p,{"profile","project","job_id"},{"profile","project","job_id"});
        const auto selected=profiles_.find(text(p.at("profile"),64));
        need(selected!=profiles_.end() && selected->second.retain_candidate && !owned_world.empty(),
            "Retention requires a configured project owner.",-32004);
        const auto& profile=selected->second;
        const auto project=contained(profile.project_root,relative(p.at("project")),true);
        need(project_manifest_extension(lower_extension(project)),"Retention expects a project manifest.");
        const auto job=jobs_ ? jobs_->poll_summary(job_id(p.at("job_id"))):std::optional<Status>{};
        need(job && job->state==State::succeeded && !job->result.empty(),"Select a completed candidate job.",-32009);
        const auto result=Json::parse(job->result);
        need(result.value("kind",std::string{})=="game_verification" && result.contains("checkpoint") &&
            result.value("profile_fingerprint",std::string{})==profile.fingerprint && result.at("passed")==true,
            "Select a passing candidate from this profile.",-32009);
        return Json::parse(verified_result(profile.retain_candidate(project,owned_world,
            absolute(result.at("checkpoint")),digest(result.at("report_sha256")))));
    }
    if(method=="development.compile" || method=="development.publish" || method=="development.export" ||
        method=="development.verify" || method=="development.candidate") {
        const bool compile=method=="development.compile",publish=method=="development.publish";
        const bool verify_checks=method=="development.verify";
        const bool candidate=method=="development.candidate";
        if(compile)fields(p,{"request_id","executable","project","output","configuration","restore","compiler_server","timeout_ms"},{"request_id","executable","project","output"});
        else if(publish)fields(p,{"request_id","profile","project","output","type","timeout_ms"},{"request_id","profile","project","output","type"});
        else if(verify_checks)fields(p,{"request_id","profile","project","output","export_job_id","expected_suite_sha256","timeout_ms"},
            {"request_id","profile","project","output","export_job_id","expected_suite_sha256"});
        else if(candidate)fields(p,{"request_id","profile","project","expected_suite_sha256","timeout_ms"},
            {"request_id","profile","project","expected_suite_sha256"});
        else fields(p,{"request_id","profile","project","output","timeout_ms"},{"request_id","profile","project","output"});
        const auto id=request_id(p.at("request_id"));Request request;std::optional<fs::path> reservation;
        const auto timeout=p.value("timeout_ms",Json(compile ? 600000:900000));
        need(timeout.is_number_integer() && timeout>=100 && timeout<=(compile ? 600000:900000),"Invalid development timeout.");
        Json normalized={{"method",method},{"request_id",id},{"timeout_ms",timeout}};
        std::string project_name,output_name,type;const Profile* profile=nullptr;
        if(compile) {
            require_gameplay_tools();
            need(profiles_.empty() || !std::ranges::all_of(profiles_,[](const auto& item) {
                return item.second.precompiled_only;
            }),"C# compilation requires a build tools profile. Use Set up gameplay builds in Creator.",-32004);
            const auto executable=absolute(p.at("executable")),project=absolute(p.at("project")),output=absolute(p.at("output"));
            require_gameplay_tools(project);
            need(lower_extension(project)==".csproj","Compile expects a C# project (.csproj).");
            const auto configuration=p.contains("configuration") ? text(p.at("configuration"),32):std::string("Debug");need(configuration=="Debug" || configuration=="Release","Configuration must be Debug or Release.");
            const auto restore=p.contains("restore") ? p.at("restore"):Json(true);need(restore.is_boolean(),"Restore must be a boolean.");
            // Only lexical/type admission precedes exact replay. The worker
            // owns actual file/session checks; retry never probes a tool that
            // may have been removed after the original accepted request.
            if(p.contains("compiler_server")) {
                const auto server=absolute(p.at("compiler_server")).lexically_normal();
                auto filename=utf8(server.filename());
                std::transform(filename.begin(),filename.end(),filename.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});
                need(filename=="vbcscompiler.dll","Compiler server expects an absolute VBCSCompiler.dll path.");
#ifndef _WIN32
                throw ServiceError(-32602,"Owned compiler servers currently require Windows.");
#endif
                request.compiler_server=server;
                normalized["compiler_server"]=utf8(server);
            }
            normalized.update({{"executable",utf8(executable)},{"project",utf8(project)},{"output",utf8(output)},{"configuration",configuration},{"restore",restore}});
            request.executable=executable;request.working_directory=project.parent_path();
            request.arguments={"build",utf8(project),"-c",configuration,"--nologo","--disable-build-servers","--artifacts-path",utf8(output/"artifacts"),"-o",utf8(output/"managed")};
            if(!restore.get<bool>())request.arguments.push_back("--no-restore");
            if(request.compiler_server) {
                // The actual session pipe is appended on the worker, never
                // included in request receipts or selected by the caller.
                const auto disabled=std::find(request.arguments.begin(),request.arguments.end(),"--disable-build-servers");
                request.arguments.erase(disabled);
                request.arguments.insert(request.arguments.end(),{"-p:UseSharedCompilation=true","-nodeReuse:false","-m:1","-v:normal"});
            }
        }else {
            const auto name=text(p.at("profile"),64);const auto selected=profiles_.find(name);need(selected!=profiles_.end(),"Development profile is unavailable.",-32004);profile=&selected->second;
            if(publish)require_gameplay_tools();
            if(publish && profile->precompiled_only)
                throw ServiceError(-32004,"Native gameplay publishing requires a build tools profile. Use Set up gameplay builds in Creator.");
            need(publish ? bool(profile->verify_publish):bool(profile->verify_export),"Development profile does not enable this operation.",-32004);
            if(verify_checks || candidate)need(profile->verify_checks && profile->verification_suite && profile->inspect_project && !owned_world.empty(),
                "Game verification requires a configured project owner.",-32004);
            if(candidate)need(bool(profile->build_candidate),"This profile does not support building candidates.",-32004);
            project_name=relative(p.at("project"));
            normalized.update({{"profile",name},{"fingerprint",profile->fingerprint},{"project",project_name}});
            if(!candidate) {output_name=relative(p.at("output"));normalized["output"]=output_name;}
            if(publish) {type=text(p.at("type"),512);need(game_type(type),"Invalid compiled C# gameplay type name.");normalized["type"]=type;}
            if(verify_checks || candidate) {
                if(verify_checks)normalized["export_job_id"]=job_id(p.at("export_job_id"));
                normalized["expected_suite_sha256"]=digest(p.at("expected_suite_sha256"));
            }
        }
        if(const auto prior=receipts_.find(id);prior!=receipts_.end()) {
            need(prior->second.params==normalized,"Development request ID was reused with different parameters.",-32009);
            return {{"job_id",prior->second.job},{"replayed",true},{"receipt_scope","session"}};
        }
        need(!used_requests_.contains(id),"Development receipt expired; inspect existing jobs instead of resubmitting this ID.",-32009);
        need(used_requests_.size()<4096,"Session development request budget exhausted.",-32090);
        if(!compile) {
            const auto project=contained(profile->project_root,project_name,true);
            if(publish)require_gameplay_tools(project);
            const auto extension=lower_extension(project);
            need(publish ? extension==".csproj" : project_manifest_extension(extension),"Unexpected development project extension.");
            fs::path output;
            Json candidate_identity, candidate_guards;
            std::string candidate_suite;
            if(candidate) {
                const auto suite=Json::parse(profile->verification_suite(project,owned_world,"{}"));
                need(suite.at("exists")==true && suite.at("sha256")==normalized.at("expected_suite_sha256"),
                    "The current verification suite differs from the requested SHA-256.",-32009);
                candidate_suite=suite.at("text").get<std::string>();
                const auto summary=Json::parse(profile->inspect_project(project));
                const auto project_id=request_id(summary.at("project_id"));
                output=project.parent_path().parent_path()/".poima-history"/project_id/candidate_name(id);
                checked_components(output);
                candidate_identity={{"project_id",project_id},{"revision",summary.at("revision")},
                    {"suite_sha256",suite.at("sha256")},{"profile_fingerprint",profile->fingerprint}};
                candidate_guards={{"manifest_sha256",summary.at("manifest_sha256")},{"world_sha256",summary.at("world_sha256")},
                    {"suite_sha256",suite.at("sha256")}};
            } else output=contained(profile->output_root,output_name,false);
            need(!fs::exists(fs::symlink_status(output)),"Development output must name a new path.",-32009);
            for(const auto& prior:output_reservations_)need(!overlap(output,prior),"Development output is already reserved.",-32009);
            request.working_directory=profile->project_root;request.environment=profile->environment;reservation=output;
            if(publish) {
                request.executable=profile->python;request.arguments={utf8(profile->publisher),"--project",utf8(project),"--type",type,"--output",utf8(output),"--dotnet",utf8(profile->dotnet),"--rid",profile->target_rid};
                if(!profile->authoring_pack.empty())request.arguments.insert(request.arguments.end(),{"--authoring-pack",utf8(profile->authoring_pack),"--authoring-sha256",profile->authoring_manifest_sha256});
                request.verify_success=[verify=profile->verify_publish,output,type] {return verified_result(verify(output,type));};
            }else if(candidate) {
                const auto bundle=output/"game",report=output/"candidate-checks.json";
                const auto captured=std::make_shared<Json>(std::move(candidate_identity));
                request.executable=bundle/"runtime/bin"/(profile->target_rid=="win-x64" ? "poima.exe":"poima");
                request.arguments={"game","verify",utf8(bundle/"game.json"),"--suite",utf8(output/"source/game.verify.json"),
                    "--report",utf8(report),"--expected-suite-sha256",captured->at("suite_sha256").get<std::string>(),"--completed-exit","true"};
                request.before_launch=[build=profile->build_candidate,project,output,guards=candidate_guards.dump(),captured] {
                    const auto built=Json::parse(verified_result(build(project,output,guards)));
                    for(const auto* field:{"project_id","revision","suite_sha256"})
                        need(built.at(field)==captured->at(field),"Candidate inputs changed before export.",-32009);
                    (*captured)["checkpoint"]=built.at("checkpoint");
                    (*captured)["bundle_sha256"]=digest(built.at("bundle_sha256"));
                };
                request.verify_success=[verify=profile->verify_checks,report,captured,suite=std::move(candidate_suite)] {
                    return verified_result(verify(report,captured->dump(),suite));
                };
            }else if(verify_checks) {
                need(lower_extension(output)==".json" && fs::is_directory(output.parent_path()),
                    "Verification expects a new JSON report in an existing output directory.");
                const auto previous=jobs_ ? jobs_->poll_summary(normalized.at("export_job_id").get<JobId>()):std::optional<Status>{};
                need(previous && previous->state==State::succeeded && !previous->result.empty(),
                    "Select a successful retained export job.",-32009);
                const auto exported=Json::parse(previous->result);
                need(exported.value("kind",std::string{})=="game_bundle" &&
                    exported.value("profile_fingerprint",std::string{})==profile->fingerprint,
                    "Select a successful export from this development profile.",-32009);
                const auto suite_hash=normalized.at("expected_suite_sha256");
                const auto suite=Json::parse(profile->verification_suite(project,owned_world,"{}"));
                need(suite.at("exists")==true && suite.at("sha256")==suite_hash,"The current verification suite differs from the requested SHA-256.",-32009);
                const auto current=Json::parse(profile->inspect_project(project));
                need(current.at("project_id")==exported.at("project_id"),"The export belongs to another project.",-32009);
                const auto manifest=absolute(exported.at("manifest")).make_preferred();
                checked_components(manifest);
                need(within(manifest,profile->output_root) && manifest.filename()=="game.json" && fs::is_regular_file(manifest),
                    "Verified export manifest is outside its profile or unavailable.",-32009);
                const auto bundle=manifest.parent_path();
                const auto bundle_hash=digest(exported.at("manifest_sha256"));
                const Json identity={{"project_id",exported.at("project_id")},{"revision",exported.at("source_revision")},
                    {"bundle_sha256",bundle_hash},{"suite_sha256",suite_hash}};
                request.executable=bundle/"runtime/bin"/(profile->target_rid=="win-x64" ? "poima.exe":"poima");
                request.arguments={"game","verify",utf8(manifest),"--suite",utf8(project.parent_path()/"game.verify.json"),
                    "--report",utf8(output),"--expected-suite-sha256",suite_hash.get<std::string>(),"--expected-bundle-sha256",bundle_hash,"--completed-exit","true"};
                request.before_launch=[verify=profile->verify_export,bundle,bundle_hash] {
                    const auto current=Json::parse(verified_result(verify(bundle)));
                    need(current.at("manifest_sha256")==bundle_hash,"Game bundle changed after export.",-32009);
                };
                request.verify_success=[verify=profile->verify_checks,output,identity=identity.dump(),suite=suite.at("text").get<std::string>()] {
                    return verified_result(verify(output,identity,suite));
                };
            }else {
                request.executable=profile->exporter;request.arguments={"project","build",utf8(project),"--output",utf8(output),"--runtime",utf8(profile->runtime_root)};
                request.verify_success=[verify=profile->verify_export,output] {return verified_result(verify(output));};
            }
        }
        request.timeout=std::chrono::milliseconds(timeout.get<int>());
        if(!jobs_)jobs_=std::make_unique<Jobs>();
        // Prepare all receipt allocations before accepting the asynchronous job.
        auto [entry,inserted]=receipts_.emplace(id,Receipt{normalized,0});(void)inserted;
        try { receipt_order_.push_back(id);used_requests_.insert(id);if(reservation)output_reservations_.push_back(*reservation); }
        catch(...) { receipts_.erase(entry);if(!receipt_order_.empty() && receipt_order_.back()==id)receipt_order_.pop_back();used_requests_.erase(id);throw; }
        try {
            entry->second.job=jobs_->submit(std::move(request));
        } catch(const std::exception& error) {
            if(reservation)output_reservations_.pop_back();
            receipts_.erase(entry);receipt_order_.pop_back();used_requests_.erase(id);throw ServiceError(-32090,error.what());
        }
        const auto accepted=entry->second.job;
        if(receipt_order_.size()>128) { receipts_.erase(receipt_order_.front());receipt_order_.pop_front(); }
        return {{"job_id",accepted},{"replayed",false},{"receipt_scope","session"}};
    }
    if(method=="development.jobs") {
        fields(p,{});Json result=Json::array();if(jobs_)for(const auto& item:jobs_->list())result.push_back(status(item,false));
        return {{"jobs",result},{"retained_limit",32},{"request_budget_remaining",4096-used_requests_.size()}};
    }
    const bool inspect=method=="development.inspect",diagnostics=method=="development.diagnostics",cancel=method=="development.cancel",forget=method=="development.forget";
    need(inspect || diagnostics || cancel || forget,"Unknown development operation.",-32601);
    if(diagnostics)fields(p,{"job_id","limit"},{"job_id"});
    else if(inspect)fields(p,{"job_id","include_output","include_process"},{"job_id"});
    else fields(p,{"job_id"},{"job_id"});
    if(inspect && p.contains("include_output"))need(p.at("include_output").is_boolean(),"Include output must be boolean.");
    if(inspect && p.contains("include_process"))need(p.at("include_process").is_boolean(),"Include process must be boolean.");
    const bool include_output=!inspect || p.value("include_output",true);
    const auto limit=p.value("limit",Json(32));
    if(diagnostics)need(limit.is_number_integer() && limit>=1 && limit<=128,"Diagnostic limit must be 1..128.");
    const auto id=job_id(p.at("job_id"));
    const auto prior=jobs_ ? (inspect && !include_output ? jobs_->poll_summary(id):jobs_->poll(id)):std::optional<Status>{};need(prior.has_value(),"Development job is unknown or forgotten.",-32004);
    if(forget) { need(terminal(prior->state),"Only terminal jobs can be forgotten.",-32090);need(jobs_->forget(id),"Job could not be forgotten.",-32090);return {{"job_id",id},{"forgotten",true}}; }
    if(cancel) { const bool requested=jobs_->cancel(id);auto result=status(*jobs_->poll(id),false);result["requested"]=requested;return result; }
    if(diagnostics) {
        const auto report=parse_diagnostics(prior->standard_output,prior->output_truncated,prior->standard_error,prior->error_truncated,
            terminal(prior->state),limit.get<std::size_t>());
        auto result=status(*prior,false);result["diagnostics"]=Json::array();
        for(const auto& item:report.diagnostics) {
            Json location=nullptr;
            if(item.location)location={{"line",item.location->line},
                {"column",item.location->column ? Json(*item.location->column):Json(nullptr)},
                {"end_line",item.location->end_line ? Json(*item.location->end_line):Json(nullptr)},
                {"end_column",item.location->end_column ? Json(*item.location->end_column):Json(nullptr)}};
            result["diagnostics"].push_back({{"severity",item.severity==Severity::error ? "error":"warning"},
                {"code",safe_diagnostic(item.code)},{"origin",safe_diagnostic(item.origin)},
                {"message",safe_diagnostic(item.message)},{"project",item.project.empty() ? Json(nullptr):safe_diagnostic(item.project)},
                {"location",location}});
        }
        result["recognized_lines"]=report.recognized_count;result["more"]=report.more;result["incomplete"]=report.incomplete;
        result["limit"]=limit;result["parser"]="msbuild-csharp-subset-v1";return result;
    }
    auto result=status(*prior,include_output,!include_output);
    if(inspect && p.value("include_process",false))result["process"]=process_observation(prior->process);
    return result;
}
Json Service::schemas() {
    static const auto package_ids=[] {
        auto ids=Json::array();
        const auto response=Json::parse(list_project_source_packages().json);
        for(const auto& package:response.at("result").at("packages"))
            ids.push_back(package.at("id"));
        return ids;
    }();
    const Json path={{"type","string"},{"minLength",1},{"maxLength",4096},{"description","Absolute UTF-8 path."}},
        id={{"type","integer"},{"minimum",1},{"maximum",9007199254740991LL}};
    const Json portable={{"type","string"},{"minLength",1},{"maxLength",1024},{"description","Relative portable path under the selected host profile root; no traversal or links."}},
        profile={{"type","string"},{"pattern","^[A-Za-z0-9_-]{1,64}$"}},
        receipt={{"type","string"},{"pattern","^[0-9a-f]{32}$"}},
        timeout={{"type","integer"},{"minimum",100},{"maximum",900000},{"default",900000}};
    return {
        {"development.profiles",object(Json::object())},
        {"project.package.list",object(Json::object())},
        {"project.package.install",object({{"profile",profile},{"project",portable},
            {"package",{{"enum",package_ids}}},
            {"expected_package_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},
            {"expected_project_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},
            {"expected_revision",{{"type","integer"},{"minimum",0},{"maximum",9007199254740991LL}}}},
            {"profile","project","package","expected_package_sha256","expected_project_sha256","expected_revision"})},
        {"project.source.read",object({{"profile",profile},{"project",portable},{"path",portable}},{"profile","project","path"})},
        {"project.source.write",object({{"profile",profile},{"project",portable},{"path",portable},
            {"expected_sha256",{{"type",{"string","null"}},{"pattern","^[0-9a-f]{64}$"}}},
            {"text",{{"type","string"},{"maxLength",128*1024}}}},{"profile","project","path","expected_sha256","text"})},
        {"project.verification.read",object({{"profile",profile},{"project",portable}},{"profile","project"})},
        {"project.verification.write",object({{"profile",profile},{"project",portable},
            {"expected_sha256",{{"type",{"string","null"}},{"pattern","^[0-9a-f]{64}$"}}},
            {"text",{{"type","string"},{"maxLength",1024*1024},{"description","Complete JSON text for the project's game.verify.json, using poima.game-verification version 1."},
                {"x-observation-methods",game_verification_observers}}}},
            {"profile","project","expected_sha256","text"})},
        {"project.inspect",object({{"profile",profile},{"project",portable}},{"profile","project"})},
        {"project.configure",object({{"profile",profile},{"project",portable},
            {"expected_project_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},
            {"patch",object({{"input_profile",{{"type",{"string","null"}},{"minLength",1},{"maxLength",1024},
                {"description","A persisted input profile path relative to the project manifest. Null restores engine defaults."}}}},
                {"input_profile"})}},{"profile","project","expected_project_sha256","patch"})},
        {"project.gameplay.adopt",object({{"profile",profile},{"project",portable},{"artifact",portable},{"request_id",receipt},
            {"expected_project_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},
            {"expected_artifact_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},
            {"values",{{"type","object"},{"description","Optional native-validated initial primitive gameplay values; no runtime activation."}}}},
            {"profile","project","artifact","request_id","expected_project_sha256","expected_artifact_sha256"})},
        {"development.publish",object({{"request_id",receipt},{"profile",profile},{"project",portable},{"output",portable},
            {"type",{{"type","string"},{"minLength",1},{"maxLength",512},{"pattern","^[A-Za-z_][A-Za-z0-9_]*([.+][A-Za-z_][A-Za-z0-9_]*)*$"}}},{"timeout_ms",timeout}},
            {"request_id","profile","project","output","type"})},
        {"development.export",object({{"request_id",receipt},{"profile",profile},{"project",portable},{"output",portable},{"timeout_ms",timeout}},
            {"request_id","profile","project","output"})},
        {"development.verify",object({{"request_id",receipt},{"profile",profile},{"project",portable},{"output",portable},
            {"export_job_id",id},{"expected_suite_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},{"timeout_ms",timeout}},
            {"request_id","profile","project","output","export_job_id","expected_suite_sha256"})},
        {"development.candidate",object({{"request_id",receipt},{"profile",profile},{"project",portable},
            {"expected_suite_sha256",{{"type","string"},{"pattern","^[0-9a-f]{64}$"}}},{"timeout_ms",timeout}},
            {"request_id","profile","project","expected_suite_sha256"})},
        {"project.candidate.retain",object({{"profile",profile},{"project",portable},{"job_id",id}},{"profile","project","job_id"})},
        {"development.compile",object({{"request_id",{{"type","string"},{"pattern","^[0-9a-f]{32}$"}}},{"executable",path},{"project",path},{"output",path},
            {"configuration",{{"enum",{"Debug","Release"}},{"default","Debug"}}},{"restore",{{"type","boolean"},{"default",true}}},
            {"compiler_server",{{"type","string"},{"minLength",1},{"maxLength",4096},
                {"description","Optional absolute VBCSCompiler.dll selector for an engine-owned Windows compiler session. Omit for isolated builds. Startup failures fail the job; ordinary SDK fallback is reported separately. The worker selects the private pipe."}}},{"timeout_ms",{{"type","integer"},{"minimum",100},{"maximum",600000},{"default",600000}}}}, {"request_id","executable","project","output"})},
        {"development.jobs",object(Json::object())},
        {"development.inspect",object({{"job_id",id},{"include_output",{{"type","boolean"},{"default",true}}},
            {"include_process",{{"type","boolean"},{"default",false},{"description","Opt in to retained ordinary-job process and cleanup observations. Null before the runner is observed; no live process probing or exit-cause inference."}}}},{"job_id"})},
        {"development.diagnostics",object({{"job_id",id},{"limit",{{"type","integer"},{"minimum",1},{"maximum",128},{"default",32}}}},{"job_id"})},
        {"development.cancel",object({{"job_id",id}},{"job_id"})},
        {"development.forget",object({{"job_id",id}},{"job_id"})}};
}
}
