// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "poima/scene.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <span>
#include <string_view>
#include <tuple>

namespace poima::render_displacement {
constexpr std::size_t max_group_drawables=128;

struct BudgetDrawable {
    Bounds bounds;
    std::string_view id;
    std::uint64_t patches;
    bool camera_visible;
};
struct BudgetSelection {
    std::array<bool,max_group_drawables> admitted{};
    std::uint32_t groups=0, rejected_groups=0;
};

inline bool may_share_surface(const Bounds& a,const Bounds& b) {
    for(std::size_t axis=0;axis<3;++axis) {
        // Displaced positions reach the GPU through float model transforms.
        // Merge bounds within a conservative allowance for transform rounding.
        const double magnitude=std::max({1.0,std::abs(a.minimum[axis]),std::abs(a.maximum[axis]),
            std::abs(b.minimum[axis]),std::abs(b.maximum[axis])});
        const double margin=.0001 + magnitude*4e-6;
        if(a.maximum[axis]+margin<b.minimum[axis] || b.maximum[axis]+margin<a.minimum[axis])return false;
    }
    return true;
}

inline BudgetSelection select_budget(std::span<const BudgetDrawable> drawables,
    const std::array<double,3>& eye,std::uint64_t capacity) {
    BudgetSelection selection;
    if(drawables.size()>max_group_drawables)return selection;
    std::array<std::size_t,max_group_drawables> parents{};
    const auto root=[&](std::size_t item) {
        while(parents[item]!=item) {
            parents[item]=parents[parents[item]];
            item=parents[item];
        }
        return item;
    };
    for(std::size_t i=0;i<drawables.size();++i) {
        parents[i]=i;
        for(std::size_t j=0;j<i;++j)
            if(may_share_surface(drawables[i].bounds,drawables[j].bounds))
                parents[root(i)]=root(j);
    }

    struct Group {
        std::uint64_t patches=0;
        double nearest=0;
        std::string_view id;
        bool has_camera_draw=false, admitted=false;
    };
    std::array<Group,max_group_drawables> groups{};
    std::array<std::size_t,max_group_drawables> ordered{};
    for(std::size_t i=0;i<drawables.size();++i) {
        const auto& draw=drawables[i];
        auto& group=groups[root(i)];
        if(!draw.patches)continue;
        double distance=0;
        for(std::size_t axis=0;axis<3;++axis) {
            const double delta=eye[axis]-std::clamp(eye[axis],draw.bounds.minimum[axis],draw.bounds.maximum[axis]);
            distance+=delta*delta;
        }
        if(!group.patches || draw.camera_visible>group.has_camera_draw)
            group.nearest=distance;
        else if(draw.camera_visible==group.has_camera_draw)
            group.nearest=std::min(group.nearest,distance);
        if(!group.patches || draw.id<group.id)group.id=draw.id;
        group.has_camera_draw|=draw.camera_visible;
        group.patches+=draw.patches;
    }
    for(std::size_t i=0;i<drawables.size();++i)
        if(groups[i].patches)ordered[selection.groups++]=i;
    std::sort(ordered.begin(),ordered.begin()+selection.groups,[&](std::size_t a,std::size_t b) {
        const auto& left=groups[a];
        const auto& right=groups[b];
        return std::tuple{!left.has_camera_draw,left.nearest,left.id,a}<
            std::tuple{!right.has_camera_draw,right.nearest,right.id,b};
    });
    for(const auto index:std::span(ordered).first(selection.groups)) {
        auto& group=groups[index];
        if(group.patches>capacity) {
            ++selection.rejected_groups;
            continue;
        }
        group.admitted=true;
        capacity-=group.patches;
    }
    for(std::size_t i=0;i<drawables.size();++i)selection.admitted[i]=groups[root(i)].admitted;
    return selection;
}
}
