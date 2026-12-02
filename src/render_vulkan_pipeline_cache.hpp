// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/core.hpp"
#include "vulkan_pipeline_cache_file.hpp"
#include "render_vulkan_instance.hpp"

namespace poima::render_vulkan {

class PipelineCache {
public:
    // Cache lifetime is owned by NVRHI, which must outlive calls here.
    void prepare(vk::Device device,vk::PipelineCache cache,const vk::PhysicalDeviceProperties& properties,
                 const vk::detail::DispatchLoaderDynamic& dispatch,RenderDiagnostics& diagnostics) noexcept;
    void save(vk::Device device,const vk::detail::DispatchLoaderDynamic& dispatch) noexcept;

private:
    std::filesystem::path path_;
    std::string key_;
    vulkan_cache_file::Adapter adapter_{};
    vk::PipelineCache cache_{};
};
}
