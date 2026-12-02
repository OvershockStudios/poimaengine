// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <nvrhi/nvrhi.h>

#include <stdexcept>
#include <vector>

namespace poima::render_vertex_color {

inline constexpr unsigned vertex_slot(bool products) { return products ? 2u : 1u; }

inline nvrhi::InputLayoutHandle make_input_layout(nvrhi::IDevice& device, nvrhi::IInputLayout& base,
                                                  nvrhi::IShader& shader, bool products) {
    const auto count = products ? 5u : 4u;
    std::vector<nvrhi::VertexAttributeDesc> attributes;
    attributes.reserve(count + 1);
    for (unsigned index = 0; index < count; ++index) attributes.push_back(*base.getAttributeDesc(index));
    attributes.push_back(nvrhi::VertexAttributeDesc().setName("COLOR").setFormat(nvrhi::Format::RGBA32_FLOAT)
        .setElementStride(4 * sizeof(float)).setBufferIndex(vertex_slot(products)));
    auto layout = device.createInputLayout(attributes.data(), static_cast<unsigned>(attributes.size()), &shader);
    if (!layout) throw std::runtime_error("Vertex color input layout creation failed.");
    return layout;
}

}
