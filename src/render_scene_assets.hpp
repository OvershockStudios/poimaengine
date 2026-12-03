// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/profiler.hpp"
#include "render_material_key.hpp"
#include "render_scene_draw.hpp"
#include "render_shadow_index_ranges.hpp"

#include <chrono>
#include <functional>
#include <map>
#include <set>
#include <utility>
#include <vector>

namespace poima::render_environment_ibl { class Resources; }

namespace poima::render_scene_assets {

using MaterialBindings = std::map<MaterialKey, nvrhi::BindingSetHandle>;
inline constexpr std::uint32_t layer_texture_begin = 20, layer_texture_end = 24;
inline constexpr std::uint32_t layer_repeat_sampler = 7, layer_mask_sampler = 8;
constexpr bool material_texture_slot(std::uint32_t slot) noexcept {
    return slot < 5 || (slot >= layer_texture_begin && slot < layer_texture_end);
}

struct Upload {
    nvrhi::IDevice& device;
    std::function<void(std::uint64_t)> await_submission;
    bool bc7_srgb_supported = false;
};

struct GeometryDemand {
    std::uint32_t lod=0;
    profiling::GeometryConsumer consumer=profiling::GeometryConsumer::unknown;
};

struct MaterialInputs {
    nvrhi::IBindingLayout* layout;
    nvrhi::IBuffer* frame;
    nvrhi::IBuffer* lights;
    nvrhi::IBuffer* counts;
    nvrhi::IBuffer* indices;
    nvrhi::IBuffer* objects;
    nvrhi::ITexture* shadow;
    const render_environment_ibl::Resources& environment;
    nvrhi::ITexture* cloud_shadow = nullptr;
    nvrhi::ISampler* cloud_shadow_sampler = nullptr;
    nvrhi::IBuffer* water_columns = nullptr;
};

struct RetainHooks {
    std::function<void(const std::set<TextureBindingKey>&)> shadow_materials;
    std::function<void(const std::set<const MeshAsset*>&, const std::set<std::string>&)> skins;
};

struct Statistics {
    std::size_t geometries, materials, images, texture_bytes;
    std::size_t geometry_pages, geometry_page_bytes, geometry_page_written_bytes, geometry_page_live_bytes;
};

class Cache {
public:
    void initialize_defaults();
    void release_gpu() noexcept;
    void invalidate_materials() noexcept;
    bool has_pending_uploads() const noexcept { return pending_copies_ != 0; }
    void flush_uploads(const Upload& upload);
    void begin_preparation_profile(std::uint64_t preparation) noexcept;
    void link_preparation_submission(RenderSubmission) noexcept;
    void clear_preparation_link() noexcept;
    void report_preparation_profile() noexcept;

    render_draw::Geometry geometry(const Upload& upload, const std::shared_ptr<const MeshAsset>& mesh,
                                   const nvrhi::BufferHandle& unit_box, GeometryDemand demand={});
    const render_draw::Geometry& geometry_for(const MeshAsset* mesh) const;
    Bounds bounds(const MeshAsset* mesh);
    const render_shadow_index_ranges::Hierarchy* shadow_ranges(const MeshAsset* mesh);

    nvrhi::TextureHandle upload_texture(const Upload& upload, const std::shared_ptr<const TextureImage>& image);
    const nvrhi::TextureHandle& texture_for(const TextureImage* image) const;
    nvrhi::BindingSetHandle height_binding(const Upload& upload, nvrhi::IBindingLayout& layout,
                                          const std::shared_ptr<const TextureImage>& image);
    nvrhi::BindingSetHandle material(const Upload& upload, const MaterialInputs& inputs, const MeshAsset* mesh,
                                     const MaterialTextures* textures, MaterialBindings* foreground = nullptr);
    TextureBindingKey base_color_key(const MeshAsset* mesh, const MaterialTextures* textures);

    void retain_scene(const SceneSnapshot& scene, MaterialBindings* foreground, const RetainHooks& hooks);
    Statistics statistics() const noexcept;

private:
    using MaterialSource = std::pair<const MeshAsset*, const MaterialTextures*>;
    const MaterialKey& material_key(const MeshAsset* mesh, const MaterialTextures* textures);

    struct GeometryPage {
        nvrhi::BufferHandle vertices, indices;
        std::size_t vertex_end=0, index_end=0;
        std::size_t live_slices=0, live_bytes=0;
    };
    void allocate_geometry_buffers(const Upload& upload, const nvrhi::BufferDesc& vertices,
        const nvrhi::BufferDesc& indices, nvrhi::BufferHandle& vertex_buffer, nvrhi::BufferHandle& index_buffer);
    bool place_geometry(const Upload& upload, render_draw::Geometry& geometry, nvrhi::BufferDesc vertices,
                        nvrhi::BufferDesc indices);
    void release_geometry_slice(const render_draw::Geometry& geometry);

    struct MeshUpload {
        std::shared_ptr<const MeshAsset> mesh;
        render_draw::Geometry geometry;
        GeometryDemand demand;
    };
    struct ImageUpload {
        std::shared_ptr<const TextureImage> image;
        nvrhi::TextureHandle texture;
    };
    void make_upload_room(const Upload& upload, std::size_t bytes, std::size_t copies);

    struct PreparationProfile {
        bool active = false;
        std::uint64_t geometry_buffers = 0, shadow_hierarchies = 0;
        std::chrono::nanoseconds geometry_allocate{}, shadow_hierarchy{}, upload_wait{};
        std::uint64_t preparation=0;
        profiling::DeferredContext attribution;
        bool has_geometry_batch=false;
    } preparation_profile_;
    void profile_geometry_batch(std::uint64_t wait_ns) noexcept;

    std::map<const MeshAsset*, render_draw::Geometry> geometry_;
    std::vector<GeometryPage> geometry_pages_;
    bool geometry_pages_enabled_ = false;
    std::map<const MeshAsset*, Bounds> bounds_;
    std::map<const MeshAsset*, render_shadow_index_ranges::Hierarchy> shadow_ranges_;
    std::map<const MeshAsset*, std::shared_ptr<const MeshAsset>> mesh_owners_;
    std::map<const MaterialTextures*, std::shared_ptr<const MaterialTextures>> material_owners_;
    std::map<const TextureImage*, std::shared_ptr<const TextureImage>> image_owners_;
    std::map<MaterialSource, MaterialKey> material_keys_;
    MaterialBindings materials_;
    std::map<const TextureImage*, nvrhi::BindingSetHandle> height_bindings_;
    nvrhi::SamplerHandle height_sampler_;
    std::map<const TextureImage*, nvrhi::TextureHandle> textures_;
    std::map<SamplerKey, nvrhi::SamplerHandle> samplers_;
    std::shared_ptr<const TextureImage> white_image_;
    std::size_t texture_bytes_ = 0;
    std::size_t vertex_color_bytes_ = 0;
    // Staging owns both ends of every copy until the batch has completed.
    std::vector<MeshUpload> pending_meshes_;
    std::vector<ImageUpload> pending_images_;
    std::size_t pending_bytes_ = 0, pending_copies_ = 0;
};

} // namespace poima::render_scene_assets
