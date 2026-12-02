// SPDX-License-Identifier: Apache-2.0
#include "render_vulkan_pipeline_cache.hpp"
#include "world_storage.hpp"

#include <cstring>
#include <stdexcept>

namespace fs=std::filesystem;
namespace cache=poima::vulkan_cache_file;

namespace {
std::string driver_blob;
bool reject_seed=false, incomplete_read=false;
unsigned seed_calls=0,destroy_calls=0;

VKAPI_ATTR VkResult VKAPI_CALL create(VkDevice,const VkPipelineCacheCreateInfo* info,const VkAllocationCallbacks*,VkPipelineCache* out) {
    ++seed_calls;
    if (reject_seed) return VK_ERROR_UNKNOWN;
    if (std::string_view(static_cast<const char*>(info->pInitialData),info->initialDataSize)!=driver_blob) return VK_ERROR_UNKNOWN;
    *out=reinterpret_cast<VkPipelineCache>(3);
    return VK_SUCCESS;
}
VKAPI_ATTR VkResult VKAPI_CALL merge(VkDevice,VkPipelineCache,std::uint32_t,const VkPipelineCache*) { return VK_SUCCESS; }
VKAPI_ATTR void VKAPI_CALL destroy(VkDevice,VkPipelineCache,const VkAllocationCallbacks*) { ++destroy_calls; }
VKAPI_ATTR VkResult VKAPI_CALL get(VkDevice,VkPipelineCache,std::size_t* size,void* data) {
    if (data && incomplete_read) return VK_INCOMPLETE;
    *size=driver_blob.size();
    if (data) std::memcpy(data,driver_blob.data(),driver_blob.size());
    return VK_SUCCESS;
}
void expect(bool result) {
    if (!result) throw std::runtime_error("Vulkan pipeline cache lifecycle fixture failed.");
}
}

int main(int argc,char** argv) {
    expect(argc==2);
    const auto directory=fs::absolute(argv[1]);
    expect(fs::create_directory(directory));
#ifdef _WIN32
    expect(SetEnvironmentVariableW(L"POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY",directory.c_str())!=0);
#else
    expect(setenv("POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY",directory.c_str(),1)==0);
#endif
    driver_blob.resize(64);
    driver_blob[0]=32; driver_blob[4]=1; driver_blob[8]=7; driver_blob[12]=8; driver_blob[16]=9; driver_blob[40]=41;
    vk::PhysicalDeviceProperties properties{};
    properties.vendorID=7; properties.deviceID=8; properties.pipelineCacheUUID[0]=9;
    vk::detail::DispatchLoaderDynamic dispatch;
    dispatch.vkCreatePipelineCache=create;
    dispatch.vkMergePipelineCaches=merge;
    dispatch.vkDestroyPipelineCache=destroy;
    dispatch.vkGetPipelineCacheData=get;
    const vk::PipelineCache borrowed(reinterpret_cast<VkPipelineCache>(2));
    poima::render_vulkan::PipelineCache first;
    poima::RenderDiagnostics report;
    first.prepare({},borrowed,properties,dispatch,report);
    expect(report.vulkan_pipeline_cache->seed_status=="missing" && seed_calls==0);
    const auto file=directory/("pipeline-v1-"+report.vulkan_pipeline_cache->key+".bin");
    {
        const poima::world_detail::WriterLock lock(fs::path(file).concat(".lock"));
        first.save({},dispatch);
        expect(!fs::exists(file));
    }
    first.save({},dispatch);
    const auto bytes=cache::read(file);
    expect(!bytes.empty());

    poima::render_vulkan::PipelineCache fresh;
    fresh.prepare({},borrowed,properties,dispatch,report);
    expect(report.vulkan_pipeline_cache->seed_status=="merged" && seed_calls==1 && destroy_calls==1);
    expect(report.vulkan_pipeline_cache->seed_bytes==driver_blob.size());
    incomplete_read=true;
    fresh.save({},dispatch);
    expect(cache::read(file)==bytes && !fs::exists(fs::path(file).concat(".pending")));
    incomplete_read=false;

    reject_seed=true;
    poima::render_vulkan::PipelineCache rejected;
    rejected.prepare({},borrowed,properties,dispatch,report);
    expect(report.vulkan_pipeline_cache->seed_status=="driver_rejected");
    reject_seed=false;

    auto damaged=bytes;
    damaged.back()^=1;
    poima::world_detail::write_flushed(file,damaged);
    const auto prior_calls=seed_calls;
    poima::render_vulkan::PipelineCache corrupt;
    corrupt.prepare({},borrowed,properties,dispatch,report);
    expect(report.vulkan_pipeline_cache->seed_status=="invalid" && seed_calls==prior_calls);
    const auto unrelated=directory/"unrelated.txt";
    const auto stale=fs::path(file).concat(".pending");
    const std::string sentinel="Unrelated file shared by the stale cache staging link.";
    poima::world_detail::write_flushed(unrelated,sentinel);
    fs::create_hard_link(unrelated,stale);
    corrupt.save({},dispatch);
    expect(cache::read(file)==bytes);
    std::ifstream preserved(unrelated,std::ios::binary);
    std::string actual(sentinel.size(),'\0');
    expect(bool(preserved.read(actual.data(),static_cast<std::streamsize>(actual.size()))) && actual==sentinel);
    preserved.close();
    expect(fs::equivalent(unrelated,stale));
    fs::remove_all(directory);
}
