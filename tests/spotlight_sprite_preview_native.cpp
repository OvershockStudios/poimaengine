// SPDX-License-Identifier: Apache-2.0
#include "poima/assets.hpp"
#include "poima/core.hpp"

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>

namespace {
using namespace poima;

void check(bool ok,const char* failure) {
    if(!ok)throw std::runtime_error(failure);
}

SceneLight spotlight(std::string name,std::array<float,3> color) {
    SceneLight light;
    light.entity_id=std::move(name);
    light.light.kind=LightKind::spot;
    light.light.enabled=true;
    light.light.color=color;
    light.light.intensity=8;
    light.light.inner_angle=45;
    light.light.outer_angle=60;
    light.light.range=10;
    light.light.shadow.enabled=true;
    light.light.shadow.distance=10;
    light.light.shadow.normal_bias=0;
    return light;
}

SceneSnapshot make_scene() {
    SceneSnapshot scene;
    scene.world_id="sprite-spot-native";
    scene.camera_id="camera";
    scene.presentation_source_id=new_presentation_source_id();
    scene.camera_world=identity_matrix();
    scene.vertical_fov=90;
    scene.near_plane=.25;
    scene.far_plane=12;
    scene.lighting.preview=false;
    scene.lighting.environment.ambient={0,0,0};
    scene.lighting.lights={spotlight("red",{1,0,0}),spotlight("green",{0,1,0})};

    auto mesh=std::make_shared<MeshAsset>();
    for(const auto& point:{std::array<float,3>{-12,-12,0},{12,-12,0},{12,12,0},{-12,12,0}}) {
        MeshVertex vertex;
        vertex.position=point;
        vertex.normal={0,0,1};
        mesh->vertices.push_back(vertex);
    }
    mesh->indices={0,1,2,0,2,3};
    SceneObject background{};
    background.albedo={0,0,0};
    background.entity_id="background";
    background.world=identity_matrix();
    background.world[14]=-8;
    background.mesh=mesh;
    background.cast_shadows=false;
    background.receive_shadows=false;
    PbrMaterial black;
    black.base_color={0,0,0};
    black.emissive={0,0,0};
    black.metallic=1;
    black.roughness=1;
    black.double_sided=true;
    background.material=black;
    scene.objects.push_back(background);

    auto image=std::make_shared<TextureImage>();
    image->mips.push_back({1,1,{255,255,255,255}});
    auto& sprites=scene.particle_sprites;
    sprites.styles={{std::string(64,'a'),image,0}};
    sprites.spotlight_entities={"red","green"};
    sprites.instances={
        {1,0,{-.9,0,-4},.38f,{.25f,.25f,.25f,.5f},{0,0,1,1},1,1},
        {2,0,{0,0,-4},.38f,{.25f,.25f,.25f,.5f},{0,0,1,1}},
        {3,0,{.9,0,-4},.38f,{.25f,.25f,.25f,.5f},{0,0,1,1},2,1}};
    return scene;
}

RenderReport capture(int gpu,bool deferred,const std::filesystem::path& image,const SceneSnapshot& scene) {
    RenderOptions options;
    options.frames=2;
    options.width=options.height=256;
    options.samples=1;
    options.gpu=gpu;
    const auto utf8=image.lexically_normal().u8string();
    options.capture.assign(utf8.begin(),utf8.end());
    options.capture_exclusive=true;
    options.deferred=deferred;
    options.scene_product_probes={{99,128},{128,128},{156,128}};
    auto report=run_render_scene(options,scene);
    if(!report.success || !report.capture_written || !report.hardware || report.validation_errors) {
        std::cerr<<"Capture failed: "<<options.capture<<" GPU="<<report.gpu_name
            <<" written="<<report.capture_written<<" hardware="<<report.hardware
            <<" presented="<<report.frames_presented<<" errors="<<report.validation_errors
            <<" detail="<<report.detail<<std::endl;
        throw std::runtime_error("Native spotlight fixture capture failed.");
    }
    check(report.diagnostics.last_draws.sprite_instances==3 && report.diagnostics.last_draws.sprite_batches==1,
        "Mixed sprites must retain their single shared texture batch.");
    return report;
}

void probe(const RenderReport& report,std::size_t card,std::array<double,3> expected) {
    const auto& observed=report.diagnostics.scene_products.probes.at(card).resolved_hdr;
    for(std::size_t i=0;i<expected.size();++i)
        check(std::isfinite(observed[i]) && std::abs(observed[i]-expected[i])<.004,
            "Native spotlight or preserved alpha probe differs.");
}

std::string file_bytes(const std::filesystem::path& path) {
    std::ifstream stream(path,std::ios::binary);
    check(bool(stream),"Missing capture file.");
    return {std::istreambuf_iterator<char>(stream),std::istreambuf_iterator<char>()};
}
}

int main(int argc,char** argv) {
    try {
        check(argc==4,"Usage: poima-spotlight-sprite-preview-test OUTPUT GPU forward|deferred");
        const std::filesystem::path out=argv[1];
        check(out.is_absolute() && !std::filesystem::exists(out),"Fresh absolute output required.");
        check(std::filesystem::create_directory(out),"Cannot create fresh output.");
        const int gpu=std::stoi(argv[2]);
        const std::string path=argv[3];
        check(gpu>=0 && (path=="forward" || path=="deferred"),"Explicit GPU and lighting path required.");
        const bool deferred=path=="deferred";
        auto active=make_scene();
        auto preview=active;
        preview.lighting.preview=true; // Finalization replaces both raw spots with one directional light.
        auto unlit=preview;
        for(auto& sprite:unlit.particle_sprites.instances) {
            sprite.spotlight=0;
            sprite.spotlight_gain=0;
        }
        const auto replaced=capture(gpu,deferred,out/"preview-raw-two-spots.bmp",preview);
        const auto baseline=capture(gpu,deferred,out/"preview-no-bindings.bmp",unlit);
        check(replaced.gpu_name==baseline.gpu_name &&
            file_bytes(out/"preview-raw-two-spots.bmp")==file_bytes(out/"preview-no-bindings.bmp"),
            "Preview fallback changed unlit image bytes.");
        constexpr std::array<double,3> base{.125,.125,.125};
        for(std::size_t card=0;card<3;++card)probe(replaced,card,base);
        const double d2=16+.9*.9;
        const double fresh=.125*(1+8*(1-(d2/100)*(d2/100))/d2);
        const auto mixed=capture(gpu,deferred,out/"two-active-spots-mixed-same-texture.bmp",active);
        probe(mixed,0,{fresh,.125,.125});
        probe(mixed,1,base);
        probe(mixed,2,{.125,fresh,.125});
        active.lighting.lights.erase(active.lighting.lights.begin());
        const auto shifted=capture(gpu,deferred,out/"active-ordinal-shift.bmp",active);
        probe(shifted,0,base);
        probe(shifted,1,base);
        probe(shifted,2,{.125,fresh,.125});
        check(shifted.gpu_name==replaced.gpu_name && mixed.gpu_name==replaced.gpu_name,"GPU changed.");
        std::cout<<"Spotlight sprites: exact preview fallback, shared texture mix, two light colors and ordinal shift on "
            <<mixed.gpu_name<<'\n';
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 1;
    }
}
