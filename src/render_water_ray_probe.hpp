// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/core.hpp"
#include "poima/water_ray_probe_cs.hpp"
#include "render_embedded_shader.hpp"
#include "render_height_fog.hpp"

#include <algorithm>
#include <cstdlib>
#include <span>
#include <stdexcept>
#include <string_view>

namespace poima::water_ray_probe {

inline bool requested() {
    const auto* value = std::getenv("POIMA_WATER_RAY_PROBES");
    return value && std::string_view(value) == "1";
}

class Probe {
public:
    void prepare(nvrhi::IDevice& device, nvrhi::IBuffer* frame, nvrhi::ITexture* depth,
                 nvrhi::IBuffer* columns, nvrhi::IBuffer* reservoirs, nvrhi::IBuffer* sheets) {
        if (!pipeline_) {
            using Item = nvrhi::BindingLayoutItem;
            const auto layout = device.createBindingLayout(nvrhi::BindingLayoutDesc().setVisibility(nvrhi::ShaderType::Compute)
                .addItem(Item::PushConstants(0, sizeof(Parameters))).addItem(Item::ConstantBuffer(1))
                .addItem(Item::Texture_SRV(1)).addItem(Item::StructuredBuffer_SRV(7))
                .addItem(Item::StructuredBuffer_SRV(10)).addItem(Item::StructuredBuffer_SRV(11))
                .addItem(Item::StructuredBuffer_SRV(13)).addItem(Item::StructuredBuffer_UAV(0)));
            const auto shader = create_embedded_shader(&device,
                nvrhi::ShaderDesc(nvrhi::ShaderType::Compute).setEntryName("compute_main"), poima_water_ray_probe_cs);
            if (!layout || !shader) throw std::runtime_error("Unable to create the water ray probe shader.");
            const auto pipeline = device.createComputePipeline(nvrhi::ComputePipelineDesc().setComputeShader(shader).addBindingLayout(layout));
            const auto points = device.createBuffer(nvrhi::BufferDesc().setByteSize(64 * sizeof(SceneProductProbe))
                .setStructStride(sizeof(SceneProductProbe)).setInitialState(nvrhi::ResourceStates::ShaderResource)
                .setKeepInitialState(true));
            const auto rows = device.createBuffer(nvrhi::BufferDesc().setByteSize(64 * sizeof(Row)).setStructStride(sizeof(Row))
                .setCanHaveUAVs(true).setInitialState(nvrhi::ResourceStates::UnorderedAccess).setKeepInitialState(true));
            const auto readback = device.createBuffer(nvrhi::BufferDesc().setByteSize(64 * sizeof(Row)).setCpuAccess(nvrhi::CpuAccessMode::Read)
                .setInitialState(nvrhi::ResourceStates::CopyDest).setKeepInitialState(true));
            if (!pipeline || !points || !rows || !readback)
                throw std::runtime_error("Unable to allocate water ray probe resources.");
            layout_ = layout;
            points_ = points;
            rows_ = rows;
            readback_ = readback;
            pipeline_ = pipeline;
        }
        using Item = nvrhi::BindingSetItem;
        bindings_ = device.createBindingSet(nvrhi::BindingSetDesc().addItem(Item::PushConstants(0, sizeof(Parameters)))
            .addItem(Item::ConstantBuffer(1, frame)).addItem(Item::Texture_SRV(1, depth))
            .addItem(Item::StructuredBuffer_SRV(7, columns)).addItem(Item::StructuredBuffer_SRV(10, reservoirs))
            .addItem(Item::StructuredBuffer_SRV(11, sheets)).addItem(Item::StructuredBuffer_SRV(13, points_))
            .addItem(Item::StructuredBuffer_UAV(0, rows_)), layout_);
        if (!bindings_) throw std::runtime_error("Unable to bind water ray probe inputs.");
    }

    void record(nvrhi::ICommandList& commands, std::span<const SceneProductProbe> points,
                const height_fog::WaterParameters* water) {
        if (points.empty() || points.size() > 64) throw std::runtime_error("Water ray probes require 1 to 64 capture points.");
        const auto count = static_cast<std::uint32_t>(points.size());
        const Parameters parameters{water ? *water : height_fog::WaterParameters{}, {count, water ? 1u : 0u, 0, 0}};
        commands.writeBuffer(points_, points.data(), points.size_bytes());
        commands.setComputeState(nvrhi::ComputeState().setPipeline(pipeline_).addBindingSet(bindings_));
        commands.setPushConstants(&parameters, sizeof(parameters));
        commands.dispatch(1);
        commands.copyBuffer(readback_, 0, rows_, 0, count * sizeof(Row));
    }

    std::vector<SceneProductWaterRay> read(nvrhi::IDevice& device, std::span<const SceneProductSample> samples) {
        if (samples.empty() || samples.size() > 64) throw std::runtime_error("Water ray capture count is invalid.");
        const auto* mapped = static_cast<const Row*>(device.mapBuffer(readback_, nvrhi::CpuAccessMode::Read));
        if (!mapped) throw std::runtime_error("Unable to map water ray capture.");
        std::array<Row, 64> rows;
        std::copy_n(mapped, samples.size(), rows.begin());
        device.unmapBuffer(readback_);
        std::vector<SceneProductWaterRay> result;
        result.reserve(samples.size());
        for (std::size_t i = 0; i < samples.size(); ++i) {
            const auto& r = rows[i];
            auto& p = samples[i];
            if (r.x != p.x || r.y != p.y || r.depth[0] != p.depth)
                throw std::runtime_error("Water ray capture does not match its scene product.");
            result.push_back({r.x, r.y, r.flags, r.interface_kind,
                {r.ray[0], r.ray[1], r.ray[2]}, r.ray[3], r.depth[1], r.depth[2], r.depth[3]});
        }
        return result;
    }

    nvrhi::IBuffer* readback() const noexcept { return readback_.Get(); }

private:
    struct alignas(16) Parameters { height_fog::WaterParameters water; std::array<std::uint32_t, 4> controls; };
    struct Row {
        std::uint32_t x, y, flags, interface_kind;
        std::array<float, 4> ray, depth;
    };
    static_assert(sizeof(Parameters) == 64 && sizeof(Row) == 48 && sizeof(SceneProductProbe) == 8);
    nvrhi::BindingLayoutHandle layout_;
    nvrhi::ComputePipelineHandle pipeline_;
    nvrhi::BindingSetHandle bindings_;
    nvrhi::BufferHandle points_, rows_, readback_;
};

}
