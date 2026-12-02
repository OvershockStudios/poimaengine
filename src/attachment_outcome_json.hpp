// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/runtime.hpp"
#include <nlohmann/json.hpp>

namespace poima {
inline nlohmann::json attachment_outcome_rows(const std::map<std::string,RuntimeAttachmentOutcome>& outcomes) {
    using Json=nlohmann::json;
    auto rows=Json::array();
    for(const auto& [id,outcome]:outcomes) {
        Json row={{"entity",id},{"anchor",outcome.anchor}};
        if(const auto* frame=std::get_if<RuntimeAttachmentFrameMiss>(&outcome.detail)) {
            row["status"]="frame_miss";
            row["position_error_m"]=frame->position_error_m;row["position_limit_m"]=frame->position_limit_m;
            row["rotation_error_deg"]=frame->rotation_error_deg ? Json(*frame->rotation_error_deg) : Json(nullptr);
            row["rotation_limit_deg"]=frame->rotation_limit_deg;
        } else if(const auto* surface=std::get_if<RuntimeAttachmentSurfaceMiss>(&outcome.detail)) {
            row["status"]="surface_miss";
            row["probe_index"]=surface->probe_index;row["target_triangle"]=surface->target_triangle;
            row["distance_m"]=surface->distance_m;row["distance_limit_m"]=surface->distance_limit_m;
            if(surface->orientation) {
                const auto& miss=*surface->orientation;
                using Kind=RuntimeAttachmentOrientationMiss::Kind;
                row["orientation"]={{"failed_limit",miss.kind==Kind::MinimumOffset ?
                    "minimum_normal_offset_m" : "maximum_normal_alignment"},
                    {"value",miss.value ? Json(*miss.value) : Json(nullptr)},{"limit",miss.limit}};
            }
        } else if(const auto* blocked=std::get_if<RuntimeAttachmentReleaseBlocked>(&outcome.detail)) {
            row["status"]="release_blocked";
            row["obstacle"]=blocked->obstacle;row["penetration_m"]=blocked->penetration_m;
        } else if(const auto* reach=std::get_if<RuntimeAttachmentReachBlocked>(&outcome.detail)) {
            row["status"]="reach_blocked";
            row["obstacle"]=reach->obstacle;row["segment"]=reach->segment;row["interval"]=reach->interval;
            row["fraction"]=reach->fraction;row["penetration_m"]=reach->penetration_m;
            using Pose=RuntimeAttachmentReachBlocked::Pose;
            switch(reach->pose) {
                case Pose::Unchanged:break;
                case Pose::Previous:row["pose"]="previous";break;
                case Pose::Animation:row["pose"]="animation";break;
                case Pose::Unresolved:row["pose"]="unresolved";break;
                case Pose::Blended:row["pose"]="blended";break;
                case Pose::Steered:row["pose"]="steered";break;
            }
        } else row["status"]=std::holds_alternative<RuntimeAttachmentReleased>(outcome.detail) ? "released" : "transferred";
        rows.push_back(std::move(row));
    }
    return rows;
}
}
