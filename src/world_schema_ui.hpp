// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <nlohmann/json.hpp>

namespace poima::world_schema::detail {
void add_ui_schemas(nlohmann::json& discovery, const nlohmann::json& id,
                    const nlohmann::json& revision, const nlohmann::json& stable_id,
                    const nlohmann::json& page_limit);
}
