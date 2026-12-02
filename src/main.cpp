// SPDX-License-Identifier: Apache-2.0
#include "poima/core.hpp"
#include "poima/world.hpp"
#include "world_stdio.hpp"
#include "poima/editor.hpp"
#include "poima/shared_session.hpp"
#include "poima/mcp.hpp"
#include "poima/project.hpp"
#include "poima/game_launch.hpp"

#include <exception>
#include <algorithm>
#include <array>
#include <charconv>
#include <set>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace {
bool endpoint_name(std::string_view text) {
    return !text.empty() && text.size()<=64 && std::all_of(text.begin(),text.end(),[](char c) {
        return (c>='a' && c<='z') || (c>='A' && c<='Z') || (c>='0' && c<='9') || c=='_' || c=='-';
    });
}
int run_mcp_cli(int argc,char** argv) {
    // Startup and usage failures must not put the ordinary CLI envelope on
    // MCP stdout. Only the established protocol session writes that stream.
    const auto usage=[](const char* message) {std::cerr<<message<<'\n';return 2;};
    const bool draft=argc>=5 && std::string_view(argv[2])=="--project" && std::string_view(argv[4])=="--draft";
    const bool draft_source=draft && argc==6 && std::string_view(argv[5])=="--gameplay-source";
    if(argc<4 || argc>8 || (draft ? argc!=5 && !draft_source : argc%2!=0))return usage("Use: mcp (--project <project-manifest> | --world <world.json>) [--development-profiles file.json] | mcp --project <draft-manifest> --draft [--gameplay-source] | mcp --endpoint <name> [--timeout-ms N] [--review-revision N].");
    const std::string_view kind=argv[2],value=argv[3];
    if(value.empty() || value.starts_with("--"))return usage("Missing MCP project path, world path or endpoint.");
    unsigned timeout=30000;
    std::optional<std::uint64_t> review_revision;
    std::string profiles;
    if(kind=="--world" || kind=="--project") {
        if(argc>6)return usage("Standalone MCP accepts only one development profiles file.");
        if(argc==6 && !draft) {
            if(std::string_view(argv[4])!="--development-profiles" || !*argv[5] || std::string_view(argv[5]).starts_with("--"))return usage("Standalone MCP accepts only --development-profiles file.json after the target.");
            profiles=argv[5];
        }
    } else if(kind=="--endpoint") {
        if(!endpoint_name(value))return usage("Invalid MCP endpoint name.");
        bool timeout_set=false;
        for(int i=4;i<argc;i+=2) {
            const std::string_view option=argv[i],number=argv[i+1];
            std::uint64_t parsed_number=0;
            const auto parsed=std::from_chars(number.data(),number.data()+number.size(),parsed_number);
            if(parsed.ec!=std::errc{} || parsed.ptr!=number.data()+number.size())
                return usage("MCP endpoint options require nonnegative integers.");
            if(option=="--timeout-ms" && !timeout_set) {
                if(parsed_number<100 || parsed_number>600000)return usage("MCP connection timeout must be 100..600000 milliseconds.");
                timeout=static_cast<unsigned>(parsed_number);
                timeout_set=true;
            } else if(option=="--review-revision" && !review_revision) {
                if(parsed_number>poima::mcp_max_review_revision)return usage("MCP review revision exceeds the safe JSON integer range.");
                review_revision=parsed_number;
            } else return usage("Unknown or repeated MCP endpoint option.");
        }
    } else return usage("Choose exactly one MCP project path, world path or endpoint.");
    try {
        if(kind=="--endpoint")return poima::run_mcp_connected(std::string(value),timeout,review_revision);
        if(draft)return poima::run_mcp_draft(std::string(value),draft_source);
        const auto path=kind=="--project" ? poima::project_world_path(std::string(value)):std::string(value);
        return poima::run_mcp_world(path,profiles);
    } catch(const std::exception& error) {
        std::cerr<<"Poima MCP session failed: "<<error.what()<<'\n';return 4;
    }
}
poima::Reply run(int argc, char** argv) {
    if (argc == 1) return poima::help();
    const std::string_view command = argv[1];
    if(command=="project") {
        if(argc<4)return poima::usage_error("Use: project create <directory> --name <name> [--gameplay] | inspect <project-manifest> | package list | package install <project-manifest> --request <request.json> | adopt-gameplay <project-manifest> --artifact <descriptor.json> --request <request.json> | build <project-manifest> --output <new-directory> --runtime <installed-runtime>.");
        const std::string_view action=argv[2];
        if(action=="create" && (argc==6 || (argc==7 && std::string_view(argv[6])=="--gameplay")) &&
           std::string_view(argv[4])=="--name" && *argv[3] && *argv[5])
            return poima::create_project(argv[3],argv[5],argc==7);
        if(action=="inspect" && argc==4 && *argv[3])return poima::inspect_project(argv[3]);
        if(action=="package" && std::string_view(argv[3])=="list" && argc==4)
            return poima::list_project_source_packages();
        if(action=="package" && std::string_view(argv[3])=="install" && argc==7 && *argv[4] &&
           std::string_view(argv[5])=="--request" && *argv[6]) {
            const std::string request=argv[6];
            const auto path=std::filesystem::path(std::u8string(request.begin(),request.end()));
            std::error_code error;
            if(!std::filesystem::is_regular_file(std::filesystem::symlink_status(path,error)) || error)
                return poima::usage_error("Source package installation requires a regular request JSON file without a symlink.");
            std::ifstream input(path,std::ios::binary|std::ios::ate);
            if(!input)return poima::usage_error("Cannot read source package request.");
            const auto size=input.tellg();
            if(size<=0 || size>4096)return poima::usage_error("Source package request must contain 1 byte to 4 KiB.");
            std::string bytes(static_cast<std::size_t>(size),'\0');
            input.seekg(0);
            if(!input.read(bytes.data(),static_cast<std::streamsize>(bytes.size())) ||
               input.peek()!=std::char_traits<char>::eof())
                return poima::usage_error("Source package request changed or failed during read.");
            return poima::install_project_source_package(argv[4],{},bytes);
        }
        if(action=="adopt-gameplay" && argc==8 && *argv[3]) {
            std::string artifact,request;
            for(int i=4;i<8;i+=2) {
                if(!*argv[i+1])return poima::usage_error("Gameplay adoption requires nonempty paths.");
                const std::string_view key=argv[i];
                if(key=="--artifact" && artifact.empty())artifact=argv[i+1];
                else if(key=="--request" && request.empty())request=argv[i+1];
                else return poima::usage_error("Unknown or repeated gameplay adoption argument.");
            }
            if(!artifact.empty() && !request.empty()) {
                const auto path=std::filesystem::path(std::u8string(request.begin(),request.end()));
                std::error_code error;
                if(!std::filesystem::is_regular_file(std::filesystem::symlink_status(path,error)) || error)
                    return poima::usage_error("Gameplay adoption request must be a regular JSON file without a symlink.");
                std::ifstream input(path,std::ios::binary|std::ios::ate);
                if(!input)return poima::usage_error("Cannot read gameplay adoption request.");
                const auto size=input.tellg();
                if(size<0 || size>65536)return poima::usage_error("Gameplay adoption request exceeds 64 KiB.");
                std::string bytes(static_cast<std::size_t>(size),'\0');input.seekg(0);
                if((!bytes.empty() && !input.read(bytes.data(),static_cast<std::streamsize>(bytes.size()))) ||
                   input.peek()!=std::char_traits<char>::eof())
                    return poima::usage_error("Gameplay adoption request changed or failed during read.");
                return poima::adopt_project_gameplay(argv[3],artifact,bytes);
            }
        }
        if(action=="build" && argc==8 && *argv[3]) {
            std::string output,runtime;for(int i=4;i<8;i+=2) {
                const std::string_view key=argv[i];if(!*argv[i+1])return poima::usage_error("Project build requires nonempty paths.");
                if(key=="--output" && output.empty())output=argv[i+1];else if(key=="--runtime" && runtime.empty())runtime=argv[i+1];else return poima::usage_error("Unknown or repeated project build argument.");
            }
            if(!output.empty() && !runtime.empty())return poima::build_project(argv[3],output,runtime);
        }
        if(action=="share" && argc==8 && *argv[3]) {
            std::string output,bundle;
            for(int i=4;i<8;i+=2) {
                if(!*argv[i+1])return poima::usage_error("Share requires nonempty options.");
                const std::string_view key=argv[i];
                if(key=="--output" && output.empty())output=argv[i+1];
                else if(key=="--expected-bundle-sha256" && bundle.empty())bundle=argv[i+1];
                else return poima::usage_error("Unknown or repeated share option.");
            }
            if(!output.empty() && !bundle.empty())return poima::share_project_build(argv[3],bundle,output);
        }
        if(action=="versions" && (argc==6 || argc==8) && *argv[3] && std::string_view(argv[4])=="--project-id" && *argv[5]) {
            if(argc==6)return poima::project_versions(argv[3],argv[5]);
            if(std::string_view(argv[6])=="--before" && *argv[7])return poima::project_versions(argv[3],argv[5],argv[7]);
        }
        if(action=="recover" && argc==8 && *argv[3] && std::string_view(argv[4])=="--output" && *argv[5] &&
           std::string_view(argv[6])=="--expected-snapshot-sha256" && *argv[7])
            return poima::recover_project(argv[3],argv[5],argv[7]);
        if(action=="keep" && argc==8 && *argv[3] && std::string_view(argv[4])=="--checkpoint" && *argv[5] &&
           std::string_view(argv[6])=="--expected-snapshot-sha256" && *argv[7])
            return poima::keep_project_candidate(argv[3],argv[5],argv[7]);
        if(action=="splash" && argc==8 && *argv[3] && std::string_view(argv[4])=="--enabled" &&
           std::string_view(argv[6])=="--expected-manifest-sha256" && *argv[7]) {
            const std::string_view value=argv[5];
            if(value!="true" && value!="false")return poima::usage_error("Splash setting expects true or false.");
            return poima::set_project_startup_splash(argv[3],value=="true",argv[7]);
        }
        if(action=="configure") {
            if(argc!=8 || !*argv[3])
                return poima::usage_error("Use: project configure <project-manifest> --patch JSON --expected-manifest-sha256 SHA256.");
            std::string_view patch,expected;
            for(int i=4;i<8;i+=2) {
                const std::string_view key=argv[i],value=argv[i+1];
                if(value.empty() || value.starts_with("--"))
                    return poima::usage_error("Project configure options require nonempty values.");
                if(key=="--patch" && patch.empty())patch=value;
                else if(key=="--expected-manifest-sha256" && expected.empty())expected=value;
                else return poima::usage_error("Unknown or repeated project configure option.");
            }
            return poima::configure_project(argv[3],std::string(patch),std::string(expected));
        }
        if(action=="draft" && argc==8 && *argv[3] && std::string_view(argv[4])=="--output" && *argv[5] &&
           std::string_view(argv[6])=="--expected-base-sha256" && *argv[7])
            return poima::draft_project(argv[3],argv[5],argv[7]);
        if(action=="draft-changes" && argc==8 && *argv[3] && std::string_view(argv[4])=="--draft" && *argv[5] &&
           std::string_view(argv[6])=="--expected-base-sha256" && *argv[7])
            return poima::project_draft_changes(argv[3],argv[5],argv[7]);
        if(action=="integrate" && argc==8 && *argv[3] && std::string_view(argv[4])=="--output" && *argv[5] &&
           std::string_view(argv[6])=="--request" && *argv[7]) {
            const std::string request=argv[7];
            const auto path=std::filesystem::path(std::u8string(request.begin(),request.end()));
            std::error_code error;
            if(!std::filesystem::is_regular_file(std::filesystem::symlink_status(path,error)) || error)
                return poima::usage_error("Draft integration requires a regular request JSON file without a symlink.");
            std::ifstream input(path,std::ios::binary|std::ios::ate);
            if(!input)return poima::usage_error("Cannot read draft integration request.");
            const auto size=input.tellg();
            if(size<=0 || size>1024*1024)return poima::usage_error("Draft integration request must contain 1 byte to 1 MiB.");
            std::string bytes(static_cast<std::size_t>(size),'\0');
            input.seekg(0);
            if(!input.read(bytes.data(),static_cast<std::streamsize>(bytes.size())) ||
               input.peek()!=std::char_traits<char>::eof())
                return poima::usage_error("Draft integration request changed or failed during read.");
            return poima::integrate_project_drafts(argv[3],argv[5],bytes);
        }
        if(argc==6 && *argv[3] && *argv[5]) {
            const std::string_view flag=argv[4];
            if(action=="checkpoint" && flag=="--output")return poima::checkpoint_project(argv[3],argv[5]);
            if(action=="history" && flag=="--project-id")return poima::project_history(argv[3],argv[5]);
            if(action=="recover" && flag=="--output")return poima::recover_project(argv[3],argv[5]);
        }
        return poima::usage_error("Invalid project command. Use: schema project");
    }
    if(command=="game") {
        if(argc<4 || !*argv[3])return poima::usage_error("Invalid game command. Use: schema game");
        const std::string_view action=argv[2];
        if(action=="inspect") {
            if(argc==4)return poima::inspect_game(argv[3]);
            if(argc==6 && std::string_view(argv[4])=="--expected-bundle-sha256" && *argv[5])
                return poima::inspect_game(argv[3],argv[5]);
            return poima::usage_error("Game inspect accepts optional --expected-bundle-sha256.");
        }
        if(action=="verify") {
            std::string suite,report;
            poima::GameVerificationOptions options;std::set<std::string_view> seen;
            for(int i=4;i<argc;i+=2) {
                const std::string_view key=argv[i];
                if(i+1>=argc || !*argv[i+1] || std::string_view(argv[i+1]).starts_with("--") || !seen.insert(key).second)
                    return poima::usage_error("Game verification options need distinct keys and nonempty values.");
                const std::string_view value=argv[i+1];
                if(key=="--suite")suite=value;
                else if(key=="--report")report=value;
                else if(key=="--completed-exit") {
                    if(value!="true" && value!="false")return poima::usage_error("Completion exit expects true or false.");
                    options.completed_exit=value=="true";
                } else if(key=="--expected-suite-sha256" || key=="--expected-bundle-sha256") {
                    if(value.size()!=64 || value.find_first_not_of("0123456789abcdef")!=std::string_view::npos)
                        return poima::usage_error("Expected verification hashes require 64 lowercase hexadecimal characters.");
                    (key=="--expected-suite-sha256" ? options.expected_suite_sha256 : options.expected_bundle_sha256)=value;
                } else return poima::usage_error("Unknown game verification option.");
            }
            if(suite.empty())return poima::usage_error("Game verification requires --suite.");
            if(options.completed_exit && report.empty())return poima::usage_error("Completion exit mode requires --report.");
            return poima::verify_gameplay(argv[3],suite,report,options);
        }
        if(action=="stdio") {
            poima::GameStdioOptions options;options.manifest=argv[3];std::set<std::string_view> seen;
            for(int i=4;i<argc;i+=2) {
                const std::string_view key=argv[i];
                if(i+1>=argc || !seen.insert(key).second || (key!="--save-root" && key!="--save-write-mode"))return poima::usage_error("Game stdio accepts optional --save-root and --save-write-mode only.");
                const std::string_view value=argv[i+1];
                if(value.empty() || value.starts_with("--"))return poima::usage_error("Game stdio arguments require nonempty values.");
                if(key=="--save-root")options.save_root=value;
                else {
                    if(value!="synchronous" && value!="background")return poima::usage_error("Save write mode must be synchronous or background.");
                    options.save_write_mode=value;
                }
            }
            if(options.save_write_mode && options.save_root.empty())return poima::usage_error("Save write mode requires --save-root.");
            return poima::stdio_game(options);
        }
        if(action=="serve") {
            poima::GameServeOptions options;options.manifest=argv[3];std::set<std::string_view> seen;
            for(int i=4;i<argc;i+=2) {
                const std::string_view key=argv[i];
                if(i+1>=argc || !seen.insert(key).second || (key!="--endpoint" && key!="--save-root" && key!="--save-write-mode"))return poima::usage_error("Game serve accepts one --endpoint, optional --save-root and optional --save-write-mode.");
                const std::string_view value=argv[i+1];
                if(value.empty() || value.starts_with("--"))return poima::usage_error("Game serve arguments require nonempty values.");
                if(key=="--endpoint") { if(!endpoint_name(value))return poima::usage_error("Endpoint name must be 1..64 ASCII letters/digits/_/-.");options.endpoint=value; }
                else if(key=="--save-root")options.save_root=value;
                else {
                    if(value!="synchronous" && value!="background")return poima::usage_error("Save write mode must be synchronous or background.");
                    options.save_write_mode=value;
                }
            }
            if(options.endpoint.empty())return poima::usage_error("Game serve requires --endpoint <name>.");
            if(options.save_write_mode && options.save_root.empty())return poima::usage_error("Save write mode requires --save-root.");
            return poima::serve_game(options);
        }
        if(action!="run")return poima::usage_error("Invalid game command. Use: schema game");
        poima::GameLaunchOptions options;options.manifest=argv[3];std::set<std::string_view> seen;
        for(int i=4;i<argc;++i) {
            const std::string_view key=argv[i];
            if(!seen.insert(key).second || (key!="--gpu" && key!="--frames" && key!="--replay" &&
                key!="--capture" && key!="--report" && key!="--save-root" && key!="--save-write-mode" &&
                key!="--width" && key!="--height" && key!="--samples" && key!="--lighting-path" && key!="--post-aa" &&
                key!="--reconstruction" && key!="--viewmodel-samples" && key!="--frames-in-flight" && key!="--settings-profile" &&
                key!="--settings-revision" && key!="--settings-overrides" && key!="--lens-interpolation" &&
                key!="--pose-interpolation" && key!="--default-save-root" && key!="--gpu-visibility"))
                return poima::usage_error("Unknown or repeated game run argument.");
            if(++i>=argc)return poima::usage_error("Missing game run argument value.");
            const std::string_view value=argv[i];
            if(key=="--lighting-path") {
                if(value!="forward" && value!="deferred")return poima::usage_error("Lighting path must be forward or deferred.");
                options.render.deferred=value=="deferred";options.lighting_path_explicit=true;continue;
            }
            if(key=="--post-aa") {
                if(value!="none" && value!="fxaa")return poima::usage_error("Post AA must be none or fxaa.");
                options.render.fxaa=value=="fxaa";options.post_aa_explicit=true;continue;
            }
            if(key=="--reconstruction") {
                using Mode=poima::ReconstructionMode;
                constexpr std::array modes{Mode::none,Mode::fsr3_native,Mode::fsr3_quality,Mode::fsr3_balanced,Mode::fsr3_performance};
                const auto mode=std::ranges::find(modes,value,poima::reconstruction_mode_name);
                if(mode==modes.end())return poima::usage_error("Unsupported reconstruction mode. Use: schema game.");
                options.render.reconstruction=*mode;
                options.reconstruction_explicit=true;
                continue;
            }
            if(key=="--default-save-root") {
                if(value!="true" && value!="false")return poima::usage_error("Default save root expects true or false.");
                options.default_save_root=value=="true";continue;
            }
            if(key=="--pose-interpolation") {
                if(value!="true" && value!="false")return poima::usage_error("Pose interpolation expects true or false.");
                options.pose_interpolation=value=="true";continue;
            }
            if(key=="--gpu-visibility") {
                if(value!="true" && value!="false")return poima::usage_error("GPU visibility expects true or false.");
                options.render.gpu_visibility=value=="true";continue;
            }
            if(key=="--lens-interpolation") {
                if(value!="true" && value!="false")return poima::usage_error("Lens interpolation expects true or false.");
                options.lens_interpolation=value=="true";continue;
            }
            if(key=="--save-write-mode") {
                if(value!="synchronous" && value!="background")return poima::usage_error("Save write mode must be synchronous or background.");
                options.save_write_mode=value;continue;
            }
            if(key=="--replay" || key=="--capture" || key=="--report" || key=="--save-root" || key=="--settings-profile" || key=="--settings-overrides") {
                if(value.empty() || value.starts_with("--"))return poima::usage_error("Game file arguments need nonempty paths.");
                if(key=="--replay")options.replay=value;else if(key=="--capture")options.render.capture=value;else if(key=="--save-root")options.save_root=value;else if(key=="--settings-profile")options.settings_profile=value;else if(key=="--settings-overrides") { if(value.size()>65536)return poima::usage_error("Settings overrides exceed 64 KiB.");options.settings_overrides=value; }else options.report=value;continue;
            }
            if(key=="--settings-revision") {
                std::uint64_t current=0;const auto parsed=std::from_chars(value.data(),value.data()+value.size(),current);
                if(parsed.ec!=std::errc{} || parsed.ptr!=value.data()+value.size() || current>9007199254740991ULL)return poima::usage_error("Settings revision must be a safe nonnegative JSON integer.");
                options.settings_revision=current;continue;
            }
            unsigned n=0;const auto parsed=std::from_chars(value.data(),value.data()+value.size(),n);
            if(parsed.ec!=std::errc{} || parsed.ptr!=value.data()+value.size())return poima::usage_error("Game numeric arguments require unsigned decimal integers.");
            if(key=="--gpu") { if(n>4095)return poima::usage_error("GPU must be 0..4095.");options.render.gpu=static_cast<int>(n); }
            else if(key=="--frames") { if(n<1 || n>36000)return poima::usage_error("Frames must be 1..36000; omit for interactive play.");options.max_frames=n; }
            else if(key=="--samples") { if(n!=1 && n!=4)return poima::usage_error("Samples must be 1 or 4.");options.render.samples=n;options.samples_explicit=true; }
            else if(key=="--viewmodel-samples") { if(n!=1 && n!=2 && n!=4 && n!=8)return poima::usage_error("Viewmodel samples must be 1, 2, 4 or 8.");options.render.viewmodel_samples=n; }
            else if(key=="--frames-in-flight") { if(n!=1 && n!=2)return poima::usage_error("Frames in flight must be 1 or 2.");options.render.frames_in_flight=n;options.frames_in_flight_explicit=true; }
            else { if(n<128 || n>4096)return poima::usage_error("Game dimensions must be 128..4096.");if(key=="--width")options.render.width=n;else options.render.height=n; }
        }
        if(options.save_write_mode && options.save_root.empty() && !options.default_save_root)return poima::usage_error("Save write mode requires --save-root or --default-save-root true.");
        if(!options.replay.empty() && options.lens_interpolation)return poima::usage_error("Lens interpolation is interactive only.");
        if(!options.replay.empty() && options.pose_interpolation)return poima::usage_error("Pose interpolation is interactive only.");
        if(!options.replay.empty() && options.max_frames)return poima::usage_error("Replay and interactive frame limit cannot be combined.");
        if(options.render.deferred && options.samples_explicit && options.render.samples!=1)
            return poima::usage_error("Deferred lighting requires --samples 1.");
        if(options.render.fxaa && options.samples_explicit && options.render.samples!=1)
            return poima::usage_error("FXAA requires --samples 1.");
        if(options.render.reconstruction!=poima::ReconstructionMode::none) {
            if(options.samples_explicit && options.render.samples!=1)
                return poima::usage_error("Reconstruction requires --samples 1.");
            if(options.render.fxaa)return poima::usage_error("FXAA requires --reconstruction none.");
        }
        return poima::run_game(options);
    }
    if(command=="asset-catalog") {
        if(argc!=3 || !*argv[2] || std::string_view(argv[2]).starts_with("--"))
            return poima::usage_error("Use: asset-catalog <world.json> (one JSON parameter object on standard input).");
        return poima::run_asset_catalog_query(argv[2]);
    }
    if(command=="serve" || command=="world") {
        const bool shared=command=="serve";
        const bool manifest=argc>2 && std::string_view(argv[2])=="--project";
        const int target=manifest ? 3:2;
        const int options=target+(shared ? 3:1);
        if((argc!=options && argc!=options+2) || !*argv[target] || std::string_view(argv[target]).starts_with("--") ||
            (shared && (std::string_view(argv[target+1])!="--endpoint" || !endpoint_name(argv[target+2]))))
            return poima::usage_error(shared
                ? "Use: serve (<world.json> | --project <project-manifest>) --endpoint <name> [--development-profiles file.json]."
                : "Use: world (<world.json> | --project <project-manifest>) [--development-profiles file.json].");
        std::string profiles;
        if(argc>options) {
            if(std::string_view(argv[options])!="--development-profiles")
                return poima::usage_error("Unknown "+std::string(command)+" option. Use --development-profiles <file.json>.");
            if(!*argv[options+1] || std::string_view(argv[options+1]).starts_with("--"))return poima::usage_error("Missing path for --development-profiles.");
            profiles=argv[options+1];
        }
        const auto path=manifest ? poima::project_world_path(argv[target]):std::string(argv[target]);
        if(shared)return {poima::run_shared_world(path,argv[target+2],profiles),{}};
        return {poima::run_world_session(path,profiles),{}};
    }
    if(command=="connect") {
        if((argc!=3 && argc!=5) || !endpoint_name(argv[2]))return poima::usage_error("Use: connect <endpoint> [--timeout-ms N].");
        unsigned timeout=30000;
        if(argc==5) {
            const std::string_view value=argv[4];const auto parsed=std::from_chars(value.data(),value.data()+value.size(),timeout);
            if(std::string_view(argv[3])!="--timeout-ms" || parsed.ec!=std::errc{} || parsed.ptr!=value.data()+value.size() || timeout<100 || timeout>600000)
                return poima::usage_error("Connection timeout must be 100..600000 milliseconds.");
        }
        return {poima::run_connected_session(argv[2],timeout),{}};
    }
    if(command=="editor") {
        if(argc<3 || std::string_view(argv[2]).empty() || std::string_view(argv[2]).starts_with("--"))
            return poima::usage_error("Use: editor <world.json> [--endpoint name] [--layout path.ini | --no-layout] [--gpu N] [--samples 1|4] [--viewmodel-samples 1|2|4|8] [--frames N] [--width N] [--height N] [--capture path.bmp] [--script path.json] [--report path.json]");
        poima::EditorOptions options;options.world=argv[2];options.render.width=1440;options.render.height=900;
        std::set<std::string_view> seen;
        for(int index=3;index<argc;++index) {
            const std::string_view argument=argv[index];
            if(!seen.insert(argument).second)return poima::usage_error("Repeated editor argument.");
            if(argument=="--no-layout") { options.no_layout=true;continue; }
            if(argument!="--samples" && argument!="--viewmodel-samples" && argument!="--gpu" && argument!="--frames" && argument!="--width" && argument!="--height" && argument!="--capture" && argument!="--script" && argument!="--report" && argument!="--endpoint" && argument!="--layout")
                return poima::usage_error("Unknown editor argument. Use: schema editor");
            if(++index>=argc)return poima::usage_error("Missing editor argument value.");
            const std::string_view value=argv[index];
            if(argument=="--endpoint") {
                if(!endpoint_name(value))return poima::usage_error("Endpoint name must be 1..64 ASCII letters/digits/_/-.");
                options.endpoint=value;continue;
            }
            if(argument=="--capture" || argument=="--script" || argument=="--report" || argument=="--layout") {
                if(value.empty() || value.starts_with("--"))return poima::usage_error("Editor file arguments require a nonempty path.");
                if(argument=="--capture")options.render.capture=value;
                else if(argument=="--script")options.script=value;
                else if(argument=="--layout")options.layout=value;
                else options.report=value;
                continue;
            }
            unsigned number=0;const auto parsed=std::from_chars(value.data(),value.data()+value.size(),number);
            if(parsed.ec!=std::errc{} || parsed.ptr!=value.data()+value.size())return poima::usage_error("Editor numeric arguments require an unsigned decimal integer.");
            if(argument=="--gpu") { if(number>4095)return poima::usage_error("GPU index must be 0..4095.");options.render.gpu=static_cast<int>(number); }
            else if(argument=="--samples") { if(number!=1 && number!=4)return poima::usage_error("Editor samples must be 1 or 4.");options.render.samples=number; }
            else if(argument=="--viewmodel-samples") { if(number!=1 && number!=2 && number!=4 && number!=8)return poima::usage_error("Viewmodel samples must be 1, 2, 4 or 8.");options.render.viewmodel_samples=number; }
            else if(argument=="--frames") { if(number<1 || number>36000)return poima::usage_error("Editor frame limit must be 1..36000; omit for interactive use.");options.max_frames=number; }
            else { if(number<640 || number>4096)return poima::usage_error("Editor dimensions must be 640..4096.");if(argument=="--width")options.render.width=number;else options.render.height=number; }
        }
        if(options.no_layout && !options.layout.empty())return poima::usage_error("--layout and --no-layout cannot be combined.");
        return poima::run_editor(options);
    }
    if (command == "render-smoke") {
        poima::RenderOptions options;
        std::set<std::string_view> seen;
        for (int index = 2; index < argc; ++index) {
            const std::string_view argument = argv[index];
            if (!seen.insert(argument).second) return poima::usage_error("Repeated render-smoke argument.");
            if (argument == "--allow-software") { options.allow_software = true; continue; }
            if (argument != "--frames" && argument != "--width" && argument != "--height" &&
                argument != "--gpu" && argument != "--capture")
                return poima::usage_error("Unknown render-smoke argument. Use: schema render-smoke");
            if (++index >= argc) return poima::usage_error("Missing render-smoke argument value.");
            const std::string_view value = argv[index];
            if (argument == "--capture") {
                if (value.empty() || value.starts_with("--")) return poima::usage_error("Capture needs a nonempty BMP path.");
                options.capture = value;
                continue;
            }
            unsigned number = 0;
            const auto parsed = std::from_chars(value.data(), value.data() + value.size(), number);
            if (parsed.ec != std::errc{} || parsed.ptr != value.data() + value.size())
                return poima::usage_error("Render numeric arguments require an unsigned decimal integer.");
            if (argument == "--frames") options.frames = number;
            else if (argument == "--width") options.width = number;
            else if (argument == "--height") options.height = number;
            else {
                if (number > 4095) return poima::usage_error("GPU index must be in [0, 4095].");
                options.gpu = static_cast<int>(number);
            }
        }
        return poima::render_smoke(options);
    }
    if (command == "doctor") {
        poima::DoctorOptions options;
        bool graphics_seen = false;
        bool require_seen = false;
        for (int index = 2; index < argc; ++index) {
            const std::string_view argument = argv[index];
            if (argument == "--graphics" && !graphics_seen) {
                graphics_seen = options.graphics = true;
            } else if (argument == "--require-hardware" && !require_seen) {
                require_seen = options.require_hardware = true;
            } else {
                return poima::usage_error("Unknown or repeated doctor argument. Use: doctor [--graphics] [--require-hardware]");
            }
        }
        return poima::doctor(options);
    }
    if (command == "schema") {
        if (argc != 3) return poima::usage_error("Use: schema <command>");
        return poima::schema(argv[2]);
    }
    if (argc != 2) return poima::usage_error("This command does not accept additional arguments.");
    if (command == "help" || command == "--help") return poima::help();
    if (command == "version" || command == "--version") return poima::version();
    if (command == "capabilities") return poima::capabilities();
    return poima::usage_error("Unknown command. Use: poima help");
}
} // namespace

int main_utf8(int argc, char** argv) {
    if(argc>=2 && std::string_view(argv[1])=="mcp")return run_mcp_cli(argc,argv);
    try {
        const auto reply = run(argc, argv);
        if(!reply.json.empty())std::cout << reply.json << '\n';
        return reply.exit_code;
    } catch (const std::exception& error) {
        std::cerr << "Poima internal failure: " << error.what() << '\n';
        std::cout << "{\"protocol_version\":1,\"request_id\":null,\"command\":\"cli\",\"status\":\"error\","
            "\"result\":null,\"diagnostics\":[{\"code\":\"internal_failure\",\"message\":\"Inspect stderr.\"}]}\n";
        return 4;
    }
}
#ifdef _WIN32
int wmain(int argc, wchar_t** argv) {
    std::vector<std::string> utf8;
    std::vector<char*> pointers;
    for (int i = 0; i < argc; ++i) {
        const int bytes = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, argv[i], -1, nullptr, 0, nullptr, nullptr);
        if (bytes <= 0) return 4;
        std::string text(static_cast<std::size_t>(bytes), '\0');
        WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, argv[i], -1, text.data(), bytes, nullptr, nullptr);
        text.pop_back(); utf8.push_back(std::move(text));
    }
    for (auto& text : utf8) pointers.push_back(text.data());
    return main_utf8(argc, pointers.data());
}
#else
int main(int argc, char** argv) { return main_utf8(argc, argv); }
#endif
