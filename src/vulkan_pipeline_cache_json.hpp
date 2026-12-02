// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/core.hpp"
#include <nlohmann/json.hpp>

namespace poima {
inline nlohmann::json vulkan_pipeline_cache_json(const VulkanPipelineCacheDiagnostics& cache) {
    return {{"seed_status",cache.seed_status},{"key",cache.key},
        {"seed_bytes",cache.seed_bytes},{"startup_ns",cache.startup_ns}};
}
}
