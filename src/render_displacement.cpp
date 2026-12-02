// SPDX-License-Identifier: Apache-2.0
#include "render_displacement.hpp"

#include "poima/displacement_control_vs.hpp"
#include "poima/displacement_control_colors_vs.hpp"
#include "poima/displacement_control_hs.hpp"
#include "poima/displacement_control_colors_hs.hpp"
#include "poima/displacement_control_products_vs.hpp"
#include "poima/displacement_control_products_colors_vs.hpp"
#include "poima/displacement_control_products_hs.hpp"
#include "poima/displacement_control_products_colors_hs.hpp"
#include "poima/displacement_camera_ds.hpp"
#include "poima/displacement_camera_colors_ds.hpp"
#include "poima/displacement_camera_products_ds.hpp"
#include "poima/displacement_camera_products_colors_ds.hpp"
#include "poima/displacement_shadow_ds.hpp"
#include "poima/displacement_shadow_colors_ds.hpp"
#include "render_embedded_shader.hpp"

#include <stdexcept>

namespace poima::render_displacement {

nvrhi::BindingLayoutHandle make_layout(nvrhi::IDevice& device) {
    auto layout=device.createBindingLayout(nvrhi::BindingLayoutDesc()
        .setRegisterSpaceAndDescriptorSet(2).setVisibility(nvrhi::ShaderType::Domain)
        .addItem(nvrhi::BindingLayoutItem::Texture_SRV(0))
        .addItem(nvrhi::BindingLayoutItem::Sampler(0)));
    if(!layout)throw std::runtime_error("Height displacement layout creation failed.");
    return layout;
}

nvrhi::GraphicsPipelineHandle make_pipeline(nvrhi::IDevice& device,
    nvrhi::GraphicsPipelineDesc desc, const nvrhi::FramebufferInfo& framebuffer,
    nvrhi::IBindingLayout& layout, bool shadow, bool products, bool colors) {
    const auto vertex=nvrhi::ShaderDesc(nvrhi::ShaderType::Vertex).setEntryName("displacement_vertex_main");
    const auto hull=nvrhi::ShaderDesc(nvrhi::ShaderType::Hull).setEntryName("displacement_hull_main");
    const auto domain=nvrhi::ShaderDesc(nvrhi::ShaderType::Domain)
        .setEntryName(shadow ? "displacement_shadow_main" : "displacement_camera_main");
    const auto select_shader = [&](const auto& stage, const auto& plain, const auto& colored) {
        return colors ? create_embedded_shader(&device, stage, colored) : create_embedded_shader(&device, stage, plain);
    };
    if(products && !shadow) {
        desc.VS=select_shader(vertex,poima_displacement_control_products_vs,poima_displacement_control_products_colors_vs);
        desc.HS=select_shader(hull,poima_displacement_control_products_hs,poima_displacement_control_products_colors_hs);
    } else {
        desc.VS=select_shader(vertex,poima_displacement_control_vs,poima_displacement_control_colors_vs);
        desc.HS=select_shader(hull,poima_displacement_control_hs,poima_displacement_control_colors_hs);
    }
    if(shadow)desc.DS=select_shader(domain,poima_displacement_shadow_ds,poima_displacement_shadow_colors_ds);
    else if(products)desc.DS=select_shader(domain,poima_displacement_camera_products_ds,poima_displacement_camera_products_colors_ds);
    else desc.DS=select_shader(domain,poima_displacement_camera_ds,poima_displacement_camera_colors_ds);
    if(!desc.VS || !desc.HS || !desc.DS)throw std::runtime_error("Height displacement shader creation failed.");
    desc.primType=nvrhi::PrimitiveType::PatchList;
    desc.patchControlPoints=3;
    desc.bindingLayouts.push_back(&layout);
    auto pipeline=device.createGraphicsPipeline(desc,framebuffer);
    if(!pipeline)throw std::runtime_error("Height displacement graphics pipeline creation failed.");
    return pipeline;
}

}
