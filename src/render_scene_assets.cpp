// SPDX-License-Identifier: Apache-2.0
#include "render_scene_assets.hpp"

#include "poima/assets.hpp"
#include "poima/profiler.hpp"
#include "render_environment_ibl.hpp"
#include "render_geometry_page_capacity.hpp"

#include <algorithm>
#include <stdexcept>

namespace poima::render_scene_assets {
namespace {

constexpr std::size_t texture_budget = 256 * 1024 * 1024;
constexpr std::size_t upload_payload_limit = 64 * 1024 * 1024;
constexpr std::size_t upload_copy_limit = 256;
namespace page_capacity = render_geometry_page_capacity;
constexpr std::size_t geometry_page_limit = 16;
constexpr std::size_t min_paged_meshes = 8;
static_assert(sizeof(MeshVertex) % 4 == 0 && sizeof(std::uint32_t) == 4);

bool fits_geometry_page(const MeshAsset& mesh) {
    return mesh.influences.empty() && !mesh.vertices.empty() && !mesh.indices.empty() &&
        mesh.vertices.size() <= page_capacity::limits.vertices / sizeof(MeshVertex) &&
        mesh.indices.size() <= page_capacity::limits.indices / sizeof(std::uint32_t);
}
using Clock = std::chrono::steady_clock;

void require(bool condition, const char* detail) {
    if (!condition) throw std::runtime_error(detail);
}

const std::vector<std::uint8_t>& mip_payload(const TextureMip& mip, TextureFormat format) {
    return format == TextureFormat::bc7_srgb ? mip.blocks : mip.rgba;
}

std::size_t image_bytes(const TextureImage& image) {
    std::size_t bytes = 0;
    for (const auto& mip : image.mips) bytes += mip_payload(mip, image.format).size();
    return bytes;
}

std::size_t texture_row_bytes(std::uint32_t width, const nvrhi::FormatInfo& format) {
    return ((std::size_t(width) + format.blockSize - 1) / format.blockSize) * format.bytesPerBlock;
}

SamplerKey sampler_key(const TextureMap& map) {
    return {map.wrap_s, map.wrap_t, map.min_filter, map.mag_filter};
}

const TextureMap& texture_map(const MeshAsset* mesh, const MaterialTextures* textures, std::size_t slot) {
    static const TextureMap fallback;
    return textures ? textures->maps[slot] : mesh ? mesh->textures[slot] : fallback;
}

std::array<std::shared_ptr<const TextureImage>, 4> layer_images(const MaterialTextures* textures) {
    if (!textures || !textures->surface_layer) return {};
    const auto& layer = *textures->surface_layer;
    return {layer.base_color, layer.orm, layer.normal, layer.mask};
}

nvrhi::SamplerAddressMode address_mode(int value) {
    if (value == 33071) return nvrhi::SamplerAddressMode::Clamp;
    if (value == 33648) return nvrhi::SamplerAddressMode::Mirror;
    return nvrhi::SamplerAddressMode::Wrap;
}

} // namespace

void Cache::initialize_defaults() {
    auto white = std::make_shared<TextureImage>();
    white->mips.push_back({1, 1, {255, 255, 255, 255}});
    white_image_ = std::move(white);
}

void Cache::release_gpu() noexcept {
    clear_preparation_link();
    pending_meshes_.clear();
    pending_images_.clear();
    pending_bytes_ = pending_copies_ = 0;
    geometry_.clear();
    geometry_pages_.clear();
    geometry_pages_enabled_ = false;
    materials_.clear();
    material_keys_.clear();
    height_bindings_.clear();
    height_sampler_=nullptr;
    textures_.clear();
    samplers_.clear();
    bounds_.clear();
    shadow_ranges_.clear();
    mesh_owners_.clear();
    material_owners_.clear();
    image_owners_.clear();
    white_image_.reset();
    texture_bytes_ = 0;
    vertex_color_bytes_ = 0;
}

void Cache::invalidate_materials() noexcept {
    materials_.clear();
}

void Cache::begin_preparation_profile(std::uint64_t preparation) noexcept {
    preparation_profile_ = {};
    preparation_profile_.active = profiling::active();
    if (preparation && profiling::geometry_uploads_requested()) {
        preparation_profile_.preparation = preparation;
        preparation_profile_.attribution = profiling::capture_deferred();
    }
}

void Cache::clear_preparation_link() noexcept {
    preparation_profile_.preparation=0;
    preparation_profile_.has_geometry_batch=false;
    preparation_profile_.attribution={};
}

void Cache::link_preparation_submission(RenderSubmission submission) noexcept {
    auto& p=preparation_profile_;
    if (!submission || !p.has_geometry_batch || !p.preparation) return;
    p.attribution.set_render_submission(submission);
    profiling::deferred_counter(p.attribution, "renderer.asset_upload_preparation", p.preparation);
    clear_preparation_link();
}

void Cache::profile_geometry_batch(std::uint64_t wait_ns) noexcept {
    if (pending_meshes_.empty() || !preparation_profile_.preparation ||
        !profiling::geometry_uploads_requested()) return;
    preparation_profile_.has_geometry_batch=true;
    std::uint64_t total=0, unattributed=0, overflow=0;
    profiling::counter("renderer.asset_upload_preparation_id", preparation_profile_.preparation);
    profiling::counter("renderer.asset_upload_batch_wait_ns", wait_ns);
    for (const auto& [mesh, geometry, demand] : pending_meshes_) {
        const auto vertices=mesh->vertices.size()*sizeof(MeshVertex);
        const auto indices=mesh->indices.size()*sizeof(std::uint32_t);
        const auto colors=geometry.colors ? mesh->colors.size()*sizeof(VertexColor) : 0u;
        const auto bytes=vertices+indices+colors;
        total+=bytes;
        if (!mesh->cooked_model || mesh->cooked_model->size()!=64) {
            unattributed+=bytes;
            continue;
        }
        profiling::GeometryUpload record{.vertex_bytes=vertices,.index_bytes=indices,.color_bytes=colors,
            .primitive=mesh->cooked_primitive,.lod=demand.lod,.consumer=demand.consumer};
        std::ranges::copy(*mesh->cooked_model,record.asset.begin());
        if (!profiling::record_geometry_upload(record)) overflow+=bytes;
    }
    profiling::counter("renderer.asset_geometry_copy_bytes", total);
    profiling::counter("renderer.asset_geometry_unattributed_bytes", unattributed);
    profiling::counter("renderer.asset_geometry_detail_overflow_bytes", overflow);
}

void Cache::report_preparation_profile() noexcept {
    auto& profile = preparation_profile_;
    if (!profile.active) return;
    profiling::counter("renderer.asset_geometry_allocate_buffers", profile.geometry_buffers);
    profiling::counter("renderer.asset_geometry_allocate_ns", static_cast<std::uint64_t>(profile.geometry_allocate.count()));
    profiling::counter("renderer.asset_shadow_hierarchies", profile.shadow_hierarchies);
    profiling::counter("renderer.asset_shadow_hierarchy_ns", static_cast<std::uint64_t>(profile.shadow_hierarchy.count()));
    profiling::counter("renderer.asset_upload_wait_ns", static_cast<std::uint64_t>(profile.upload_wait.count()));
    if (vertex_color_bytes_) profiling::counter("renderer.asset_vertex_color_resident_bytes", vertex_color_bytes_);
    profile.active = false;
}

void Cache::make_upload_room(const Upload& upload, std::size_t bytes, std::size_t copies) {
    if (!has_pending_uploads()) return;
    // A larger asset accepted by the existing loader may occupy a batch alone.
    if (pending_bytes_ >= upload_payload_limit || bytes > upload_payload_limit - pending_bytes_ ||
        pending_copies_ >= upload_copy_limit || copies > upload_copy_limit - pending_copies_) {
        flush_uploads(upload);
    }
}

void Cache::flush_uploads(const Upload& upload) {
    if (!has_pending_uploads()) return;
    profiling::Scope profile("renderer.asset_upload");
    const auto parameters = nvrhi::CommandListParameters().setEnableImmediateExecution(false);
    const auto commands = upload.device.createCommandList(parameters);
    require(bool(commands), "Scene asset upload command list creation failed.");
    std::uint64_t wait_ns=0;
    const auto finish_recording = [&] {
        // Close restores recorded resources to their declared read states.
        commands->close();
        const auto submission = upload.device.executeCommandList(commands);
        const auto wait_started = preparation_profile_.active ? Clock::now() : Clock::time_point{};
        upload.await_submission(submission);
        if (preparation_profile_.active) {
            const auto wait=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - wait_started);
            preparation_profile_.upload_wait+=wait;
            wait_ns=static_cast<std::uint64_t>(wait.count());
        }
        upload.device.runGarbageCollection();
    };
    commands->open();
    try {
        for (const auto& entry : pending_meshes_) {
            const auto& mesh=entry.mesh;
            const auto& geometry=entry.geometry;
            commands->writeBuffer(geometry.vertices, mesh->vertices.data(), mesh->vertices.size() * sizeof(MeshVertex),
                geometry.vertex_offset());
            commands->writeBuffer(geometry.indices, mesh->indices.data(), mesh->indices.size() * sizeof(std::uint32_t),
                geometry.index_offset());
            if (geometry.colors) commands->writeBuffer(geometry.colors, mesh->colors.data(),
                mesh->colors.size() * sizeof(VertexColor));
        }
        for (const auto& [image, texture] : pending_images_) {
            const auto& format = nvrhi::getFormatInfo(texture->getDesc().format);
            for (std::uint32_t level = 0; level < image->mips.size(); ++level) {
                const auto& mip = image->mips[level];
                commands->writeTexture(texture, 0, level, mip_payload(mip, image->format).data(),
                    texture_row_bytes(mip.width, format));
            }
        }
    } catch (...) {
        // NVRHI retains an open list. Retire any recorded copies when possible
        // before the context faults, keeping the original error.
        try { finish_recording(); } catch (...) {}
        throw;
    }
    finish_recording();
    profiling::counter("renderer.asset_upload_batches", 1);
    profiling::counter("renderer.asset_upload_payload_bytes", pending_bytes_);
    profiling::counter("renderer.asset_upload_meshes", pending_meshes_.size());
    profiling::counter("renderer.asset_upload_textures", pending_images_.size());
    profile_geometry_batch(wait_ns);
    pending_meshes_.clear();
    pending_images_.clear();
    pending_bytes_ = pending_copies_ = 0;
}

void Cache::allocate_geometry_buffers(const Upload& upload, const nvrhi::BufferDesc& vertices,
    const nvrhi::BufferDesc& indices, nvrhi::BufferHandle& vertex_buffer, nvrhi::BufferHandle& index_buffer) {
    const auto started = preparation_profile_.active ? Clock::now() : Clock::time_point{};
    vertex_buffer = upload.device.createBuffer(vertices);
    index_buffer = upload.device.createBuffer(indices);
    if (preparation_profile_.active) {
        preparation_profile_.geometry_allocate +=
            std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - started);
        preparation_profile_.geometry_buffers += bool(vertex_buffer) + bool(index_buffer);
    }
    require(vertex_buffer && index_buffer, "Imported geometry buffer creation failed.");
}

bool Cache::place_geometry(const Upload& upload, render_draw::Geometry& geometry,
    nvrhi::BufferDesc vertices, nvrhi::BufferDesc indices) {
    const auto vertex_bytes = vertices.byteSize;
    const auto index_bytes = indices.byteSize;
    auto found = std::find_if(geometry_pages_.rbegin(), geometry_pages_.rend(), [&](const GeometryPage& page) {
        return vertex_bytes <= page.vertices->getDesc().byteSize - page.vertex_end &&
            index_bytes <= page.indices->getDesc().byteSize - page.index_end;
    });
    if (found == geometry_pages_.rend()) {
        if (geometry_pages_.size() == geometry_page_limit) return false;
        auto capacity=page_capacity::limits;
        if (mesh_owners_.size()<=page_capacity::candidate_limit) {
            // The caller has already created the current mesh's cache entry.
            // Include its payload explicitly and count other uncached assets.
            page_capacity::Demand demand;
            demand.include({vertex_bytes,index_bytes});
            for (const auto& [mesh, owner] : mesh_owners_) {
                if (fits_geometry_page(*owner) && !geometry_.contains(mesh)) {
                    demand.include({owner->vertices.size()*sizeof(MeshVertex),
                        owner->indices.size()*sizeof(std::uint32_t)});
                }
            }
            capacity=demand.capacity();
        }
        vertices.byteSize = capacity.vertices;
        vertices.debugName = "Immutable geometry vertex page";
        indices.byteSize = capacity.indices;
        indices.debugName = "Immutable geometry index page";
        GeometryPage page;
        allocate_geometry_buffers(upload, vertices, indices, page.vertices, page.indices);
        geometry_pages_.push_back(std::move(page));
        found = geometry_pages_.rbegin();
    }
    auto& page = *found;
    geometry.vertices = page.vertices;
    geometry.indices = page.indices;
    geometry.immutable = {
        .vertex_offset = page.vertex_end,
        .vertex_bytes = vertex_bytes,
        .index_bytes = index_bytes,
        .index_offset = static_cast<std::uint32_t>(page.index_end),
    };
    // Append into unwritten ranges only. An already submitted draw or shadow
    // cache can retain the buffers and continue to address its original range.
    page.vertex_end += vertex_bytes;
    page.index_end += index_bytes;
    page.live_bytes += vertex_bytes + index_bytes;
    ++page.live_slices;
    return true;
}

void Cache::release_geometry_slice(const render_draw::Geometry& geometry) {
    if (geometry.colors) vertex_color_bytes_ -= geometry.colors->getDesc().byteSize;
    if (!geometry.immutable.vertex_bytes) return;
    const auto page = std::find_if(geometry_pages_.begin(), geometry_pages_.end(), [&](const GeometryPage& candidate) {
        return candidate.vertices.Get() == geometry.vertices.Get();
    });
    require(page != geometry_pages_.end() && page->live_slices, "Immutable geometry page ownership was lost.");
    page->live_bytes -= geometry.immutable.vertex_bytes + geometry.immutable.index_bytes;
    --page->live_slices;
}

render_draw::Geometry Cache::geometry(const Upload& upload, const std::shared_ptr<const MeshAsset>& mesh,
                                       const nvrhi::BufferHandle& unit_box, GeometryDemand demand) {
    if (!mesh) return {unit_box, nullptr, 36};
    if (const auto found = geometry_.find(mesh.get()); found != geometry_.end()) return found->second;

    render_draw::Geometry result;
    result.count = static_cast<std::uint32_t>(mesh->indices.size());
    nvrhi::BufferDesc vertex_desc;
    vertex_desc.byteSize = mesh->vertices.size() * sizeof(MeshVertex);
    vertex_desc.isVertexBuffer = true;
    vertex_desc.structStride = mesh->influences.empty() ? 0u : std::uint32_t(sizeof(MeshVertex));
    vertex_desc.initialState = nvrhi::ResourceStates::VertexBuffer;
    vertex_desc.keepInitialState = true;
    auto index_desc = vertex_desc;
    index_desc.structStride = 0;
    index_desc.byteSize = mesh->indices.size() * sizeof(std::uint32_t);
    index_desc.isVertexBuffer = false;
    index_desc.isIndexBuffer = true;
    index_desc.initialState = nvrhi::ResourceStates::IndexBuffer;
    const bool tinted = mesh->vertex_color_role == VertexColorRole::base_color;
    if (tinted) require(mesh->colors.size() == mesh->vertices.size(),
        "Base vertex colors must match the mesh vertex count.");
    constexpr std::size_t color_budget = 128u * 1024u * 1024u;
    const auto color_bytes = tinted ? mesh->colors.size() * sizeof(VertexColor) : 0u;
    require(color_bytes <= color_budget - vertex_color_bytes_, "GPU vertex color data exceeds the 128 MiB budget.");
    const auto bytes = vertex_desc.byteSize + index_desc.byteSize + color_bytes;
    const auto copies = tinted ? 3u : 2u;
    make_upload_room(upload, bytes, copies);
    auto& pending = pending_meshes_.emplace_back();
    try {
        // Acquire CPU bookkeeping before advancing a page's write position.
        auto& cached = geometry_.try_emplace(mesh.get()).first->second;
        if (tinted) {
            auto color_desc = vertex_desc;
            color_desc.byteSize = color_bytes;
            color_desc.structStride = 0;
            color_desc.debugName = "Imported vertex colors";
            result.colors = upload.device.createBuffer(color_desc);
            require(bool(result.colors), "GPU vertex color buffer creation failed.");
        }
        if (!geometry_pages_enabled_ || !fits_geometry_page(*mesh) || !place_geometry(upload, result, vertex_desc, index_desc))
            allocate_geometry_buffers(upload, vertex_desc, index_desc, result.vertices, result.indices);
        cached = result;
        pending = {mesh, result, demand};
    } catch (...) {
        geometry_.erase(mesh.get());
        pending_meshes_.pop_back();
        throw;
    }
    pending_bytes_ += bytes;
    pending_copies_ += copies;
    vertex_color_bytes_ += color_bytes;
    return result;
}

const render_draw::Geometry& Cache::geometry_for(const MeshAsset* mesh) const {
    return geometry_.at(mesh);
}

Bounds Cache::bounds(const MeshAsset* mesh) {
    auto [entry, inserted] = bounds_.try_emplace(mesh);
    if (inserted) entry->second = mesh_bounds(mesh);
    return entry->second;
}

const render_shadow_index_ranges::Hierarchy* Cache::shadow_ranges(const MeshAsset* mesh) {
    if (!mesh || mesh->indices.size() < render_shadow_index_ranges::minimum_index_count) return nullptr;
    auto entry = shadow_ranges_.lower_bound(mesh);
    if (entry == shadow_ranges_.end() || entry->first != mesh) {
        const auto build_started = preparation_profile_.active ? Clock::now() : Clock::time_point{};
        entry = shadow_ranges_.try_emplace(entry, mesh, *mesh);
        if (preparation_profile_.active) {
            preparation_profile_.shadow_hierarchy +=
                std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - build_started);
            ++preparation_profile_.shadow_hierarchies;
        }
    }
    const auto& hierarchy = entry->second;
    return hierarchy.empty() ? nullptr : &hierarchy;
}

nvrhi::TextureHandle Cache::upload_texture(const Upload& upload, const std::shared_ptr<const TextureImage>& image) {
    if (const auto found = textures_.find(image.get()); found != textures_.end()) return found->second;
    const bool compressed = image->format == TextureFormat::bc7_srgb;
    require(!compressed || upload.bc7_srgb_supported,
        "BC7 sRGB requires native Vulkan BC compression, linear sampling and image transfer support.");
    require(!image->mips.empty(), "Cooked material texture is missing its mip levels.");
    const auto bytes = image_bytes(*image);
    require(bytes <= texture_budget - texture_bytes_, "GPU texture data exceeds the initial 256 MiB budget.");

    nvrhi::TextureDesc desc;
    desc.width = image->mips.front().width;
    desc.height = image->mips.front().height;
    desc.mipLevels = static_cast<std::uint32_t>(image->mips.size());
    desc.format = compressed ? nvrhi::Format::BC7_UNORM_SRGB :
        image->srgb ? nvrhi::Format::SRGBA8_UNORM : nvrhi::Format::RGBA8_UNORM;
    if (compressed) {
        require(image->srgb && !image->normal_variance && !image->alpha_coverage_threshold,
            "Invalid cooked BC7 base color profile.");
        const auto& format = nvrhi::getFormatInfo(desc.format);
        auto width = desc.width;
        auto height = desc.height;
        for (const auto& mip : image->mips) {
            const auto rows = (std::size_t(height) + format.blockSize - 1) / format.blockSize;
            require(width && height && mip.width == width && mip.height == height && mip.rgba.empty() &&
                mip.blocks.size() == texture_row_bytes(width, format) * rows,
                "Invalid cooked BC7 mip dimensions or block payload.");
            width = std::max(1u, width / 2);
            height = std::max(1u, height / 2);
        }
    }
    desc.initialState = nvrhi::ResourceStates::ShaderResource;
    desc.keepInitialState = true;
    desc.debugName = "Cooked material texture";
    auto texture = upload.device.createTexture(desc);
    require(bool(texture), "Texture allocation failed.");

    make_upload_room(upload, bytes, image->mips.size());
    pending_images_.push_back({image, texture});
    pending_bytes_ += bytes;
    pending_copies_ += image->mips.size();
    texture_bytes_ += bytes;
    textures_.emplace(image.get(), texture);
    return texture;
}

const nvrhi::TextureHandle& Cache::texture_for(const TextureImage* image) const {
    return textures_.at(image);
}

nvrhi::BindingSetHandle Cache::height_binding(const Upload& upload, nvrhi::IBindingLayout& layout,
    const std::shared_ptr<const TextureImage>& image) {
    if(auto found=height_bindings_.find(image.get());found!=height_bindings_.end())return found->second;
    if(!height_sampler_) {
        nvrhi::SamplerDesc desc;
        desc.addressU=nvrhi::SamplerAddressMode::Wrap;
        desc.addressV=nvrhi::SamplerAddressMode::Wrap;
        desc.minFilter=desc.magFilter=true;
        desc.mipFilter=false;
        height_sampler_=upload.device.createSampler(desc);
        require(bool(height_sampler_),"Height texture sampler creation failed.");
    }
    const auto texture=upload_texture(upload,image);
    auto binding=upload.device.createBindingSet(nvrhi::BindingSetDesc()
        .addItem(nvrhi::BindingSetItem::Texture_SRV(0,texture,nvrhi::Format::UNKNOWN,nvrhi::TextureSubresourceSet(0,1,0,1)))
        .addItem(nvrhi::BindingSetItem::Sampler(0,height_sampler_)),&layout);
    require(bool(binding),"Height texture binding creation failed.");
    height_bindings_.emplace(image.get(),binding);
    return binding;
}

const MaterialKey& Cache::material_key(const MeshAsset* mesh, const MaterialTextures* textures) {
    const auto [position, inserted] = material_keys_.try_emplace({textures ? nullptr : mesh, textures});
    auto& key = position->second;
    if (inserted) {
        for (std::size_t slot = 0; slot < key.maps.size(); ++slot) {
            const auto& map = texture_map(mesh, textures, slot);
            key.maps[slot] = {reinterpret_cast<std::uintptr_t>(map.image.get()), sampler_key(map)};
        }
        const auto images = layer_images(textures);
        for (std::size_t slot = 0; slot < images.size(); ++slot)
            key.layer_images[slot] = reinterpret_cast<std::uintptr_t>(images[slot].get());
    }
    return key;
}

TextureBindingKey Cache::base_color_key(const MeshAsset* mesh, const MaterialTextures* textures) {
    return material_key(mesh, textures).maps.front();
}

nvrhi::BindingSetHandle Cache::material(const Upload& upload, const MaterialInputs& inputs, const MeshAsset* mesh,
                                        const MaterialTextures* textures, MaterialBindings* foreground) {
    auto& cache = foreground ? *foreground : materials_;
    require(bool(inputs.cloud_shadow) == bool(inputs.cloud_shadow_sampler), "Cloud shadow needs a texture and sampler together.");
    const auto ibl = inputs.environment.bound();
    auto* const cloud_shadow = inputs.cloud_shadow ? inputs.cloud_shadow : ibl.brdf;
    auto* const cloud_sampler = inputs.cloud_shadow_sampler ? inputs.cloud_shadow_sampler : ibl.sampler;
    const auto& key = material_key(mesh, textures);
    if (const auto found = cache.find(key); found != cache.end()) {
        // Both cloud bindings are appended by this cache. Reuse all material
        // textures across activation changes while refreshing the descriptor.
        const auto& cached = found->second->getDesc()->bindings;
        if (cached[cached.size() - 3].resourceHandle == cloud_shadow &&
            cached[cached.size() - 2].resourceHandle == cloud_sampler && cached.back().resourceHandle == inputs.water_columns)
            return found->second;
    }

    // Preserve positional binding slots as well as shader registers. The
    // masked shadow pass takes its base texture and sampler from this set.
    nvrhi::BindingSetDesc desc;
    desc.addItem(nvrhi::BindingSetItem::PushConstants(0, sizeof(render_draw::DrawIndices)))
        .addItem(nvrhi::BindingSetItem::ConstantBuffer(1, inputs.frame));
    const auto sampler_for = [&](const TextureMap& map) {
        auto& sampler = samplers_[sampler_key(map)];
        if (!sampler) {
            nvrhi::SamplerDesc sampler_desc;
            sampler_desc.addressU = address_mode(map.wrap_s);
            sampler_desc.addressV = address_mode(map.wrap_t);
            sampler_desc.minFilter = map.min_filter == 9729 || map.min_filter == 9985 || map.min_filter == 9987;
            sampler_desc.magFilter = map.mag_filter == 9729;
            sampler_desc.mipFilter = map.min_filter == 9986 || map.min_filter == 9987;
            sampler = upload.device.createSampler(sampler_desc);
            require(bool(sampler), "Texture sampler creation failed.");
        }
        return sampler;
    };
    for (std::uint32_t slot = 0; slot < 5; ++slot) {
        const auto& map = texture_map(mesh, textures, slot);
        const auto image = upload_texture(upload, map.image ? map.image : white_image_);
        auto levels = nvrhi::AllSubresources;
        if (map.min_filter == 9728 || map.min_filter == 9729) levels.setMipLevels(0, 1);
        desc.addItem(nvrhi::BindingSetItem::Texture_SRV(slot, image, nvrhi::Format::UNKNOWN, levels))
            .addItem(nvrhi::BindingSetItem::Sampler(slot, sampler_for(map)));
    }
    const auto layer_maps = layer_images(textures);
    for (std::size_t slot = 0; slot < layer_maps.size(); ++slot)
        desc.addItem(nvrhi::BindingSetItem::Texture_SRV(layer_texture_begin + static_cast<std::uint32_t>(slot),
            upload_texture(upload, layer_maps[slot] ? layer_maps[slot] : white_image_)));
    desc.addItem(nvrhi::BindingSetItem::Sampler(layer_repeat_sampler, sampler_for(TextureMap{})))
        .addItem(nvrhi::BindingSetItem::Sampler(layer_mask_sampler,
            sampler_for(TextureMap{.wrap_s=33071,.wrap_t=33071})));
    desc.addItem(nvrhi::BindingSetItem::Texture_SRV(5, inputs.shadow))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(6, inputs.lights))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(7, inputs.counts))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(8, inputs.indices))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(9, inputs.objects));
    inputs.environment.bind(desc);
    desc.addItem(nvrhi::BindingSetItem::Texture_SRV(13, cloud_shadow))
        .addItem(nvrhi::BindingSetItem::Sampler(6, cloud_sampler))
        .addItem(nvrhi::BindingSetItem::StructuredBuffer_SRV(14,inputs.water_columns));
    auto result = upload.device.createBindingSet(desc, inputs.layout);
    require(bool(result), "Material texture bindings failed.");
    cache.insert_or_assign(key, result);
    return result;
}

void Cache::retain_scene(const SceneSnapshot& scene, MaterialBindings* foreground, const RetainHooks& hooks) {
    profiling::Scope profile("renderer.asset_retain");
    std::set<const MeshAsset*> meshes;
    std::set<const MaterialTextures*> materials;
    std::set<const TextureImage*> images;
    std::set<std::string> skin_ids;
    std::set<MaterialSource> sources{{nullptr, nullptr}};
    std::set<MaterialKey> bindings{material_key(nullptr, nullptr)};
    std::set<TextureBindingKey> masks{bindings.begin()->maps.front()};
    std::set<SamplerKey> samplers{sampler_key(TextureMap{}),sampler_key(TextureMap{.wrap_s=33071,.wrap_t=33071})};

    const auto retain_image = [&](const std::shared_ptr<const TextureImage>& image) {
        if (image) {
            images.insert(image.get());
            image_owners_[image.get()] = image;
        }
    };
    retain_image(white_image_);
    const auto retain_objects = [&](const std::vector<SceneObject>& objects) {
        for (const auto& object : objects) {
            if (object.skin) skin_ids.insert(object.entity_id);
            const auto* bound_mesh = object.stream_geometry || object.mutable_geometry ? nullptr : object.mesh.get();
            if (bound_mesh) {
                meshes.insert(bound_mesh);
                mesh_owners_[bound_mesh] = object.mesh;
            }
            if (object.lods) for (const auto& level : object.lods->levels) if (level.mesh) {
                meshes.insert(level.mesh.get());
                mesh_owners_[level.mesh.get()] = level.mesh;
            }
            if(object.displacement)retain_image(object.displacement->texture);
            if (!sources.emplace(object.textures ? nullptr : bound_mesh, object.textures.get()).second) continue;
            if (object.textures) {
                materials.insert(object.textures.get());
                material_owners_[object.textures.get()] = object.textures;
            }
            const auto& key = material_key(bound_mesh, object.textures.get());
            masks.insert(key.maps.front());
            if (!bindings.insert(key).second) continue;
            for (const auto& image : layer_images(object.textures.get())) retain_image(image);
            for (std::size_t slot = 0; slot < 5; ++slot) {
                const auto& map = texture_map(bound_mesh, object.textures.get(), slot);
                retain_image(map.image);
                samplers.insert(sampler_key(map));
            }
        }
    };
    retain_objects(scene.objects);
    if (scene.viewmodel) retain_objects(scene.viewmodel->objects);
    for (const auto& style : scene.particle_sprites.styles) retain_image(style.texture);

    // Preserve pointer identities until all caches keyed by them are pruned.
    const auto stale_material = [&](const auto& item) { return !bindings.contains(item.first); };
    std::erase_if(materials_, stale_material);
    hooks.shadow_materials(masks);
    if (foreground) std::erase_if(*foreground, stale_material);
    std::erase_if(material_keys_, [&](const auto& item) { return !sources.contains(item.first); });
    std::erase_if(geometry_, [&](const auto& item) {
        if (meshes.contains(item.first)) return false;
        release_geometry_slice(item.second);
        return true;
    });
    const auto retired_pages = std::erase_if(geometry_pages_, [](const auto& page) { return !page.live_slices; });
    if (retired_pages) profiling::counter("renderer.asset_geometry_pages_retired", retired_pages);
    // Small scenes retain exact-size buffers. Count authored meshes, including
    // potential LODs, so paging can serve later visibility changes.
    std::size_t eligible_meshes = 0;
    for (const auto* mesh : meshes) {
        if (fits_geometry_page(*mesh) && ++eligible_meshes == min_paged_meshes) break;
    }
    geometry_pages_enabled_ = eligible_meshes == min_paged_meshes;
    std::erase_if(bounds_, [&](const auto& item) { return item.first && !meshes.contains(item.first); });
    std::erase_if(shadow_ranges_, [&](const auto& item) { return !meshes.contains(item.first); });
    hooks.skins(meshes, skin_ids);
    std::erase_if(height_bindings_, [&](const auto& item) { return !images.contains(item.first); });
    std::erase_if(textures_, [&](const auto& item) { return !images.contains(item.first); });
    std::erase_if(samplers_, [&](const auto& item) { return !samplers.contains(item.first); });
    std::erase_if(mesh_owners_, [&](const auto& item) { return !meshes.contains(item.first); });
    std::erase_if(material_owners_, [&](const auto& item) { return !materials.contains(item.first); });
    std::erase_if(image_owners_, [&](const auto& item) { return !images.contains(item.first); });
    texture_bytes_ = 0;
    for (const auto& [image, unused] : textures_) {
        (void)unused;
        texture_bytes_ += image_bytes(*image_owners_.at(image));
    }
}

Statistics Cache::statistics() const noexcept {
    Statistics result{geometry_.size(), materials_.size(), textures_.size(), texture_bytes_,
        geometry_pages_.size(), 0, 0, 0};
    for (const auto& page : geometry_pages_) {
        result.geometry_page_bytes += page.vertices->getDesc().byteSize + page.indices->getDesc().byteSize;
        result.geometry_page_written_bytes += page.vertex_end + page.index_end;
        result.geometry_page_live_bytes += page.live_bytes;
    }
    return result;
}

} // namespace poima::render_scene_assets
