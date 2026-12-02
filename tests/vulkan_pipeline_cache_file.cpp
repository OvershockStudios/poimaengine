// SPDX-License-Identifier: Apache-2.0
#include "vulkan_pipeline_cache_file.hpp"

#include <stdexcept>

namespace cache=poima::vulkan_cache_file;

void expect(bool result) {
    if (!result) throw std::runtime_error("Vulkan pipeline cache file contract failed.");
}

int main() {
    cache::Adapter adapter{0x1002,0x1234,42,13,{}};
    adapter.uuid[0]=37;
    std::string vulkan(64,'\0');
    const auto le=[&](std::size_t index,std::uint32_t value) {
        for (std::size_t lane=0;lane<4;++lane) vulkan[index+lane]=static_cast<char>((value>>(8*lane))&255u);
    };
    le(0,32); le(4,1); le(8,adapter.vendor); le(12,adapter.device); vulkan[16]=37;
    vulkan[40]=27;
    const auto key=cache::key(adapter,"0.0.505","shader-a");
    auto same=adapter;
    ++same.driver;
    expect(cache::key(same,"0.0.505","shader-a")!=key);
    expect(cache::key(adapter,"0.0.506","shader-a")!=key);
    expect(cache::key(adapter,"0.0.505","shader-b")!=key);
    expect(cache::key(adapter,"0.0.505","shader-a")==key);
    const auto blob=cache::pack(vulkan,key);
    expect(cache::unpack(blob,key,adapter)==vulkan);
    expect(!cache::unpack(std::string_view(blob).substr(0,blob.size()-1),key,adapter));
    expect(!cache::unpack(blob,cache::key(same,"0.0.505","shader-a"),same));
    auto corrupt=blob;
    corrupt.back()^=3;
    expect(!cache::unpack(corrupt,key,adapter));
    same=adapter; ++same.device;
    expect(!cache::unpack(blob,key,same));
    same=adapter; ++same.uuid[0];
    expect(!cache::unpack(blob,key,same));
    le(0,1000);
    expect(!cache::unpack(cache::pack(vulkan,key),key,adapter));
    le(0,32); le(4,2);
    expect(!cache::unpack(cache::pack(vulkan,key),key,adapter));
    const std::string oversize(cache::max_payload+cache::envelope_bytes+1,'x');
    expect(!cache::unpack(oversize,key,adapter));
}
