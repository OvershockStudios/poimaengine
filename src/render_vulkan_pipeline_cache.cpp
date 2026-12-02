// SPDX-License-Identifier: Apache-2.0
#include "render_vulkan_pipeline_cache.hpp"

#include "poima/build_info.hpp"
#include "poima/pipeline_cache_shader_identity.hpp"
#include "world_storage.hpp"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <random>

namespace poima::render_vulkan {
namespace {
namespace fs=std::filesystem;

fs::path requested_directory() {
#ifdef _WIN32
    constexpr auto name=L"POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY";
    const auto size=GetEnvironmentVariableW(name,nullptr,0);
    if (size<2 || size>4097) return {};
    std::wstring value(size,L'\0');
    const auto used=GetEnvironmentVariableW(name,value.data(),size);
    if (!used || used>=size) return {};
    value.resize(used);
    return fs::path(value);
#else
    const auto* value=std::getenv("POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY");
    return value ? fs::path(value) : fs::path{};
#endif
}

bool merge(vk::Device device,vk::PipelineCache destination,std::string_view data,
           const vk::detail::DispatchLoaderDynamic& dispatch) noexcept {
    VkPipelineCacheCreateInfo info{};
    info.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO;
    info.initialDataSize=data.size();
    info.pInitialData=data.data();
    VkPipelineCache source{};
    if (dispatch.vkCreatePipelineCache(device,&info,nullptr,&source)!=VK_SUCCESS) return false;
    const auto result=dispatch.vkMergePipelineCaches(device,destination,1,&source);
    dispatch.vkDestroyPipelineCache(device,source,nullptr);
    return result==VK_SUCCESS;
}
}

void PipelineCache::prepare(vk::Device device,vk::PipelineCache cache,const vk::PhysicalDeviceProperties& properties,
                            const vk::detail::DispatchLoaderDynamic& dispatch,RenderDiagnostics& diagnostics) noexcept {
    const auto started=std::chrono::steady_clock::now();
    try {
        const auto directory=requested_directory();
        if (directory.empty()) return;
        auto& report=diagnostics.vulkan_pipeline_cache.emplace();
        if (!directory.is_absolute() || !fs::is_directory(directory) || !cache) {
            report.seed_status="unavailable";
            return;
        }
        adapter_={properties.vendorID,properties.deviceID,properties.driverVersion,properties.apiVersion,{}};
        std::ranges::copy(properties.pipelineCacheUUID,adapter_.uuid.begin());
        key_=vulkan_cache_file::key(adapter_,POIMA_VERSION,vulkan_shader_identity);
        path_=directory/("pipeline-v1-"+key_+".bin");
        cache_=cache;
        report.key=key_;
        const auto present=fs::exists(fs::symlink_status(path_));
        const auto file=vulkan_cache_file::read(path_);
        const auto data=vulkan_cache_file::unpack(file,key_,adapter_);
        report.seed_status=present ? "invalid" : "missing";
        if (data) {
            report.seed_status=merge(device,cache_,*data,dispatch) ? "merged" : "driver_rejected";
            report.seed_bytes=data->size();
        }
    } catch (...) {
        if (diagnostics.vulkan_pipeline_cache) diagnostics.vulkan_pipeline_cache->seed_status="unavailable";
    }
    if (diagnostics.vulkan_pipeline_cache) diagnostics.vulkan_pipeline_cache->startup_ns=static_cast<std::uint64_t>(
        std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count());
}

void PipelineCache::save(vk::Device device,const vk::detail::DispatchLoaderDynamic& dispatch) noexcept {
    if (!cache_ || path_.empty()) return;
    try {
        // The read/merge/write lock is held only at close. A simultaneous writer
        // keeps its intact result. A later writer merges compatible prior data.
        const world_detail::WriterLock lock(fs::path(path_).concat(".lock"));
        const auto target_status=fs::symlink_status(path_);
        if (fs::exists(target_status) && !fs::is_regular_file(target_status)) return;
        const auto prior=vulkan_cache_file::read(path_);
        if (const auto data=vulkan_cache_file::unpack(prior,key_,adapter_)) (void)merge(device,cache_,*data,dispatch);
        std::size_t size=0;
        if (dispatch.vkGetPipelineCacheData(device,cache_,&size,nullptr)!=VK_SUCCESS ||
            size<=32 || size>vulkan_cache_file::max_payload) return;
        std::string data(size,'\0');
        if (dispatch.vkGetPipelineCacheData(device,cache_,&size,data.data())!=VK_SUCCESS || size>data.size()) return;
        data.resize(size);
        if (!vulkan_cache_file::compatible(data,adapter_)) return;
        const auto envelope=vulkan_cache_file::pack(data,key_);
        if (envelope==prior) return;
        std::random_device random;
        const auto staging=path_.parent_path()/(".poima-pipeline-cache-stage-"+
            std::to_string(random())+"-"+std::to_string(random()));
        const auto pending=staging/"cache.bin";
        if (!fs::create_directory(staging)) return;
        try {
            world_detail::write_flushed(pending,envelope);
            world_detail::replace_file(pending,path_);
        } catch (...) { /* Preserve the current cache on failed publication. */ }
        std::error_code ignored;
        fs::remove(pending,ignored);
        fs::remove(staging,ignored);
    } catch (...) { /* Optional cache storage must not change the render outcome. */ }
}
}
