// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <vulkan/vulkan.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string_view>

namespace poima {
// Only the explicitly requested experiment adds creation feedback or timing.
template<class Info,class Create>
auto trace_vulkan_pipeline_creation(const char* kind,Info& info,Create&& create) {
    static const bool enabled=[] {
        const auto* value=std::getenv("POIMA_VULKAN_PIPELINE_TRACE");
        return value && std::string_view(value)=="1";
    }();
    if (!enabled) return create();
    VkPipelineCreationFeedback feedback{};
    VkPipelineCreationFeedbackCreateInfo request{};
    request.sType=VK_STRUCTURE_TYPE_PIPELINE_CREATION_FEEDBACK_CREATE_INFO;
    request.pNext=info.pNext;
    request.pPipelineCreationFeedback=&feedback;
    info.pNext=&request;
    const auto start=std::chrono::steady_clock::now();
    const auto result=create();
    const auto wall=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start);
    info.pNext=request.pNext;
    const bool valid=(feedback.flags&VK_PIPELINE_CREATION_FEEDBACK_VALID_BIT)!=0;
    std::fprintf(stderr,"POIMA_VULKAN_PIPELINE %s %lld %d %u %llu\n",kind,
        static_cast<long long>(wall.count()),static_cast<int>(result),feedback.flags,
        valid ? static_cast<unsigned long long>(feedback.duration) : 0ull);
    return result;
}
}
