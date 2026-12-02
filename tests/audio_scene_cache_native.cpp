// SPDX-License-Identifier: Apache-2.0
#include "poima/assets.hpp"
#include "poima/audio.hpp"
#include <iostream>
#include <stdexcept>

#if POIMA_AUDIO
#include "audio_observer.hpp"

using namespace poima;

namespace {
void check(bool condition,const char* reason) {
    if (!condition) throw std::runtime_error(reason);
}

std::shared_ptr<const MeshAsset> panel() {
    auto mesh=std::make_shared<MeshAsset>();
    const auto quad=[&](float x,float y,float z,float size) {
        const auto first=static_cast<std::uint32_t>(mesh->vertices.size());
        for (const auto& p:std::array<std::array<float,3>,4>{
                 {{x,y,z},{x+size,y,z},{x+size,y+size,z},{x,y+size,z}}})
            mesh->vertices.push_back({p});
        for (const auto index:{0u,1u,2u,0u,2u,3u}) mesh->indices.push_back(first+index);
    };
    // The direct ray crosses the triangulated panels on their shared edges.
    quad(-1,-1,0,2);
    quad(-1,-1,1,2);
    // Unrelated authored triangles make scene preparation representative of
    // this regression without increasing the number of direct intersections.
    for (int y=0;y<125;++y)
        for (int x=0;x<125;++x)
            quad(4.f+x,4.f+y,0.f,1.f);
    return mesh;
}

void run() {
    AudioSnapshot snapshot;
    auto clip=std::make_shared<AudioClip>();
    clip->samples={.5f,.125f,-.25f};
    auto position=identity_matrix();
    position[14]=3;
    snapshot.sources.push_back({"source",{"pulse",clip,1,true},position});
    AcousticGeometry wall{"wall",identity_matrix(),panel(),{}};
    wall.world[0]=2;
    wall.world[5]=2;
    wall.world[14]=1;
    snapshot.geometry.push_back(wall);
    audio_detail::AudioObserver cached;

    const auto compare=[&](bool blocked,std::uint32_t frames=0) {
        const auto reuse=cached.observe(snapshot,frames);
        const auto fresh=observe_audio(snapshot,frames);
        const auto& a=reuse.paths.front();
        const auto& b=fresh.paths.front();
        check(reuse.triangles==fresh.triangles && a.occlusion==b.occlusion &&
              a.transmission==b.transmission && a.air==b.air && a.direction==b.direction &&
              a.distance_gain==b.distance_gain &&
              a.propagation_delay_samples==b.propagation_delay_samples &&
              (a.occlusion==0)==blocked,"Cached acoustic path differs from a fresh scene.");
        check(reuse.samples==fresh.samples,"Cached acoustic path changed captured PCM.");
        return a.transmission;
    };
    const auto original=compare(true,2048);
    for (int i=0;i<6;++i) {
        snapshot.listener[12]=i*.02;
        snapshot.listener[13]=i*.02;
        compare(true);
    }
    snapshot.geometry.front().material.transmission={.8f,.5f,.3f};
    check(compare(true,2048)!=original,"Changed transmission did not change the direct path.");
    snapshot.geometry.front().world[12]=32;
    compare(false,2048);
    snapshot.geometry.front()=wall;
    check(compare(true,2048)==original,"Restored geometry did not restore transmission.");
    snapshot.geometry.front().material.enabled=false;
    compare(false);
    snapshot.geometry.front()=wall;
    snapshot.geometry.front().world[12]=20000;
    bool rejected=false;
    try { (void)cached.observe(snapshot); } catch (const std::runtime_error&) { rejected=true; }
    check(rejected,"Cache accepted out-of-range acoustic geometry.");
    snapshot.geometry.front()=wall;
    check(compare(true)==original,"Rejected geometry changed restored transmission.");
    snapshot.geometry.clear();
    compare(false);
}
}
#endif

int main() {
#if POIMA_AUDIO
    try { run(); }
    catch (const std::exception& error) { std::cerr<<error.what()<<'\n';return 1; }
    return 0;
#else
    return 77;
#endif
}
