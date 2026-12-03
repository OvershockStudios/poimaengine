// SPDX-License-Identifier: Apache-2.0
#include "particle_scene.hpp"
#include "poima/assets.hpp"
#include "poima/runtime.hpp"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <limits>
#include <map>
#include <numeric>
#include <stdexcept>

namespace poima::particles {
namespace {
constexpr auto name_prefix = "particles/";

void require(bool condition, const char* message) {
    if (!condition) throw std::invalid_argument(message);
}

Vec3 axis(const Matrix4& matrix, std::size_t column) {
    return {matrix[column * 4], matrix[column * 4 + 1], matrix[column * 4 + 2]};
}

double dot(const Vec3& a, const Vec3& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]};
}

float mesh_coordinate(double value) {
    require(std::isfinite(value) && std::abs(value) <= std::numeric_limits<float>::max(),
        "Particle mesh coordinate is outside float bounds.");
    return static_cast<float>(value);
}

template<class Knot, class ValidMultiplier>
void validate_sprite_curve(const std::vector<Knot>& curve, ValidMultiplier valid_multiplier) {
    if (curve.empty()) return;
    require(curve.size() >= 2 && curve.size() <= max_runtime_particle_curve_knots &&
        curve.front().phase == 0 && curve.back().phase == 1,
        "Particle sprite lifetime curves require 2..8 knots with phases 0 and 1 at the endpoints.");
    double previous = -1;
    for (const auto& knot : curve) {
        require(knot.phase > previous && knot.phase <= 1, "Particle sprite phases must strictly increase.");
        require(valid_multiplier(knot.multiplier), "Particle sprite curve multiplier is out of bounds.");
        previous = knot.phase;
    }
}

template<class Knot, class Blend>
auto sample_curve(const std::vector<Knot>& curve, double phase, Blend blend) {
    for (std::size_t i = 1; i < curve.size(); ++i) {
        const auto& right = curve[i];
        if (phase > right.phase) continue;
        const auto& left = curve[i - 1];
        return blend(left.multiplier, right.multiplier, (phase - left.phase) / (right.phase - left.phase));
    }
    return curve.back().multiplier;
}

void append_quad(MeshAsset& mesh, const Instance& particle, const Matrix4& model,
    const Vec3& right, const Vec3& up, const Vec3& normal) {
    require(std::isfinite(particle.size_m) && particle.size_m > 0, "Particle size must be finite and positive.");
    const Vec3 delta{particle.position_m[0] - model[12], particle.position_m[1] - model[13], particle.position_m[2] - model[14]};
    const auto x = dot(delta, right), y = dot(delta, up);
    const double half = particle.size_m * 0.5;
    const auto x0 = mesh_coordinate(x - half), x1 = mesh_coordinate(x + half);
    const auto y0 = mesh_coordinate(y - half), y1 = mesh_coordinate(y + half);
    const auto z = mesh_coordinate(dot(delta, normal));
    // A live particle can be smaller than the coordinate spacing at the
    // edge of its emitter's spread. Its simulation instance remains intact.
    if (!(x0 < x1 && y0 < y1)) return;
    const std::array<float, 3> n{0, 0, 1};
    const std::array<float, 4> t{1, 0, 0, -1};
    const auto first = static_cast<std::uint32_t>(mesh.vertices.size());
    mesh.vertices.insert(mesh.vertices.end(), {
        {{x0, y0, z}, n, {0, 1}, t}, {{x1, y0, z}, n, {1, 1}, t},
        {{x1, y1, z}, n, {1, 0}, t}, {{x0, y1, z}, n, {0, 0}, t},
    });
    mesh.indices.insert(mesh.indices.end(), {first, first + 1, first + 2, first, first + 2, first + 3});
}
}

std::size_t sprite_texture_base_bytes(const TextureImage& texture) {
    require(!texture.mips.empty(), "Particle sprite texture requires a base mip.");
    const auto& base = texture.mips.front();
    require(base.width > 0 && base.height > 0 && base.width <= max_scene_particle_sprite_texture_side &&
        base.height <= max_scene_particle_sprite_texture_side, "Particle sprite texture dimensions must be 1..1024 pixels.");
    require(texture.format==TextureFormat::rgba8 && base.rgba.size() == std::size_t(base.width) * base.height * 4,
        "Particle sprite texture requires a complete RGBA8 base mip.");
    return base.rgba.size();
}

void validate_sprite_flipbook(const RuntimeParticleFlipbook& flipbook, const TextureMip& base) {
    require(flipbook.columns >= 1 && flipbook.columns <= max_runtime_particle_flipbook_side &&
        flipbook.rows >= 1 && flipbook.rows <= max_runtime_particle_flipbook_side,
        "Particle sprite flipbook grid dimensions must be 1..32.");
    const auto cells = flipbook.columns * flipbook.rows;
    require(flipbook.first_frame < cells && flipbook.frame_count >= 1 && flipbook.frame_count <= cells - flipbook.first_frame,
        "Particle sprite flipbook frame range must fit inside its grid.");
    require(flipbook.ticks_per_frame >= 1 && flipbook.ticks_per_frame <= max_runtime_particle_frame_ticks,
        "Particle sprite flipbook ticks per frame must be 1..36000.");
    require(base.width >= flipbook.columns && base.height >= flipbook.rows &&
        base.width % flipbook.columns == 0 && base.height % flipbook.rows == 0,
        "Particle sprite flipbook grid must evenly divide the base texture into positive whole texels.");
}

SpriteSample sample_sprite(const Instance& particle, const RuntimeParticleSprite& sprite, const TextureMip& base) {
    SpriteSample result{particle.size_m, particle.linear_rgba[3], {0, 0, base.width, base.height}, {}};
    std::copy_n(particle.linear_rgba.begin(), result.linear_rgb.size(), result.linear_rgb.begin());
    if (!sprite.size_over_life.empty() || !sprite.opacity_over_life.empty() || !sprite.tint_over_life.empty()) {
        const auto phase = static_cast<double>(particle.age_ticks) / particle.lifetime_ticks;
        const auto scalar = [](double a, double b, double t) { return std::lerp(a, b, t); };
        if (!sprite.size_over_life.empty())
            result.size_m = static_cast<float>(result.size_m * sample_curve(sprite.size_over_life, phase, scalar));
        if (!sprite.opacity_over_life.empty())
            result.opacity = static_cast<float>(result.opacity * sample_curve(sprite.opacity_over_life, phase, scalar));
        if (!sprite.tint_over_life.empty()) {
            const auto tint = sample_curve(sprite.tint_over_life, phase,
                [](const auto& a, const auto& b, double t) {
                    return std::array{std::lerp(a[0], b[0], t), std::lerp(a[1], b[1], t), std::lerp(a[2], b[2], t)};
                });
            for (std::size_t channel = 0; channel < tint.size(); ++channel)
                result.linear_rgb[channel] = static_cast<float>(result.linear_rgb[channel] * tint[channel]);
        }
    }
    if (sprite.flipbook) {
        const auto& book = *sprite.flipbook;
        const auto elapsed_frames = particle.age_ticks / book.ticks_per_frame;
        const auto frame = book.first_frame + (book.loop ? elapsed_frames % book.frame_count :
            std::min(elapsed_frames, book.frame_count - 1));
        const auto width = base.width / book.columns, height = base.height / book.rows;
        result.frame = frame;
        result.texel_rect = {(frame % book.columns) * width, (frame / book.columns) * height, width, height};
    }
    return result;
}

SpriteCatalog build_sprite_catalog(const RuntimeDefinition& definition) {
    const auto& textures = definition.particle_sprite_textures;
    require(textures.size() <= max_scene_particle_sprite_textures, "Particle sprites exceed the 16-texture budget.");
    std::size_t base_bytes = 0;
    for (const auto& [digest, texture] : textures) {
        require(digest.size() == 64 && digest.find_first_not_of("0123456789abcdef") == std::string::npos && texture,
            "Particle sprites require frozen cooked images by lowercase SHA-256.");
        const auto bytes = sprite_texture_base_bytes(*texture);
        require(bytes <= max_scene_particle_sprite_texture_bytes - base_bytes, "Particle sprites exceed the 16 MiB base-level budget.");
        base_bytes += bytes;
    }

    SpriteCatalog result;
    const auto collect = [&](const auto& entity) {
        if (!entity.particle_emitter || !entity.particle_emitter->sprite) return;
        const auto& emitter = *entity.particle_emitter;
        const auto& sprite = *emitter.sprite;
        const auto opacity = emitter.config.linear_rgba[3];
        require(std::isfinite(opacity) && opacity >= 0 && opacity <= 1, "Particle sprite opacity must be 0..1.");
        require(std::isfinite(sprite.depth_fade_m) && sprite.depth_fade_m >= 0 && sprite.depth_fade_m <= 10,
            "Particle sprite depth fade must be 0..10 m.");
        require(std::isfinite(sprite.spotlight_gain) && sprite.spotlight_gain >= 0 && sprite.spotlight_gain <= 1,
            "Particle sprite spotlight gain must be 0..1.");
        const auto unit = [](double value) { return value >= 0 && value <= 1; };
        validate_sprite_curve(sprite.size_over_life, [](double value) { return value >= 0 && value <= 8; });
        validate_sprite_curve(sprite.opacity_over_life, unit);
        validate_sprite_curve(sprite.tint_over_life, [&](const auto& rgb) {
            return std::all_of(rgb.begin(), rgb.end(), unit);
        });
        const auto texture = textures.find(sprite.texture_sha256);
        require(texture != textures.end(), "Particle sprite texture is absent from frozen assets.");
        if (sprite.flipbook) validate_sprite_flipbook(*sprite.flipbook, texture->second->mips.front());
        result.indices.emplace(std::pair(sprite.texture_sha256, sprite.depth_fade_m), 0);
    };
    for (const auto& entity : definition.entities) collect(entity);
    for (const auto& recipe : definition.templates) {
        collect(recipe);
        for (const auto& entity : recipe.entities) collect(entity);
    }
    // Canonical order also covers cold save restoration, where live template
    // instances may already be expanded in definition.entities.
    result.styles.reserve(result.indices.size());
    for (auto& [key, index] : result.indices) {
        const auto& [digest, fade] = key;
        index = static_cast<std::uint32_t>(result.styles.size());
        result.styles.push_back({digest, textures.at(digest), fade});
    }
    return result;
}

void append_ribbon_segments(SceneParticleSprites& sprites, const Matrix4& camera, std::uint64_t tick,
    std::uint32_t style, const RuntimeParticleEmitter& emitter, std::span<const RuntimeParticleRibbonSample> samples) {
    if (samples.size() < 2) return;
    const auto& texture = sprites.styles.at(style).texture->mips.front();
    const auto camera_axis = axis(camera, 2);
    std::array<Vec3, max_ribbon_samples - 1> segment_sides{};
    std::array<SpriteSample, max_ribbon_samples> appearance{};
    for (std::size_t i = 0; i < samples.size(); ++i) {
        const auto& sample = samples[i];
        Instance instance{};
        instance.age_ticks = static_cast<std::uint32_t>(tick - sample.tick);
        instance.lifetime_ticks = emitter.config.lifetime_ticks;
        instance.size_m = emitter.config.size_m;
        instance.linear_rgba = emitter.config.linear_rgba;
        appearance[i] = sample_sprite(instance, *emitter.sprite, texture);
        if (i == 0 || sample.starts_strip) continue;
        const auto& from = samples[i - 1].position_m;
        const auto& to = sample.position_m;
        const Vec3 tangent{to[0] - from[0], to[1] - from[1], to[2] - from[2]};
        auto side = cross(camera_axis, tangent);
        const double length = std::sqrt(dot(side, side));
        // A segment parallel to the view direction has no projected length.
        if (length < 1e-8 * std::sqrt(dot(tangent, tangent))) continue;
        for (auto& value : side) value /= length;
        segment_sides[i - 1] = side;
    }

    const auto edge = [&](std::size_t point, const Vec3& side, const Vec3& adjacent) {
        auto lateral = side;
        const double alignment = dot(side, adjacent);
        // Both incident segments produce the same bounded miter. A reversal
        // gets two capped edges instead of an unbounded miter and flipped UVs.
        if (dot(adjacent, adjacent) > 0 && alignment >= -.5) {
            const double reciprocal = 1 / (1 + alignment);
            for (std::size_t j = 0; j < lateral.size(); ++j)
                lateral[j] = (side[j] + adjacent[j]) * reciprocal;
        }
        std::array<Vec3, 2> corners{samples[point].position_m, samples[point].position_m};
        const auto half_width = appearance[point].size_m * .5;
        for (std::size_t j = 0; j < lateral.size(); ++j) {
            corners[0][j] -= lateral[j] * half_width;
            corners[1][j] += lateral[j] * half_width;
        }
        return corners;
    };

    for (std::size_t i = 0; i + 1 < samples.size(); ++i) {
        const auto& side = segment_sides[i];
        if (dot(side, side) == 0 || (appearance[i].size_m == 0 && appearance[i + 1].size_m == 0) ||
            (appearance[i].opacity == 0 && appearance[i + 1].opacity == 0)) continue;
        const auto older = edge(i, side, i == 0 ? Vec3{} : segment_sides[i - 1]);
        const auto newer = edge(i + 1, side, i + 2 < samples.size() ? segment_sides[i + 1] : Vec3{});
        SceneParticleSprite sprite;
        sprite.id = sprites.instances.empty() ? 1 : sprites.instances.back().id + 1;
        sprite.style = style;
        for (std::size_t j = 0; j < sprite.position_m.size(); ++j)
            sprite.position_m[j] = std::midpoint(samples[i].position_m[j], samples[i + 1].position_m[j]);
        sprite.size_m = emitter.config.size_m;
        sprite.linear_rgba = emitter.config.linear_rgba;
        sprite.linear_rgba[3] = 1;
        sprite.texel_rect = appearance[i].texel_rect;
        sprite.ribbon = SceneRibbonSegment{
            {older[0], older[1], newer[0], newer[1]},
            {appearance[i].opacity, appearance[i + 1].opacity},
            {static_cast<float>(tick - samples[i].tick) / emitter.config.lifetime_ticks,
                static_cast<float>(tick - samples[i + 1].tick) / emitter.config.lifetime_ticks}
        };
        sprites.instances.push_back(std::move(sprite));
    }
}

void append_scene_particles(SceneSnapshot& scene, std::span<const Instance> instances) {
    require(instances.size() <= max_scene_particles, "Particle scene quad budget exceeded.");
    if (instances.empty()) return;
    const auto& camera = scene.camera_world;
    const auto right = axis(camera, 0), up = axis(camera, 1), normal = axis(camera, 2);
    require(std::all_of(camera.begin(), camera.end(), [](double value) { return std::isfinite(value); }) &&
        camera[3] == 0 && camera[7] == 0 && camera[11] == 0 && camera[15] == 1 &&
        rigid_transform(camera) && dot(cross(right, up), normal) > 0,
        "Particles require a right-handed rigid camera basis.");
    require(std::none_of(scene.objects.begin(), scene.objects.end(), [](const SceneObject& object) {
        return object.entity_id.starts_with(name_prefix);
    }), "Particle scene batches already exist.");

    std::map<EmitterId, std::vector<const Instance*>> batches;
    std::uint64_t previous = 0;
    for (const auto& particle : instances) {
        require(particle.id > previous && particle.emitter != 0, "Particle IDs must be unique and in spawn order.");
        require(particle.linear_rgba[3] == 1, "Particle scene projection requires opaque color.");
        auto& batch = batches[particle.emitter];
        require(batch.empty() || batch.front()->linear_rgba == particle.linear_rgba,
            "A particle batch must share one emitter color.");
        batch.push_back(&particle);
        previous = particle.id;
    }
    require(batches.size() <= max_emitters, "Particle scene emitter budget exceeded.");

    std::vector<SceneObject> objects;
    objects.reserve(batches.size());
    for (const auto& [emitter, batch] : batches) {
        auto mesh = std::make_shared<MeshAsset>();
        mesh->vertices.reserve(batch.size() * 4);
        mesh->indices.reserve(batch.size() * 6);
        mesh->has_uv = true;
        mesh->material.base_color = {0, 0, 0};
        mesh->material.metallic = 0;
        std::copy_n(batch.front()->linear_rgba.begin(), 3, mesh->material.emissive.begin());
        validate_pbr_material(mesh->material);

        SceneObject object{};
        object.entity_id = name_prefix + std::to_string(emitter);
        object.world = camera;
        std::copy(batch.front()->position_m.begin(), batch.front()->position_m.end(), object.world.begin() + 12);
        object.albedo = mesh->material.base_color;
        object.material = mesh->material;
        object.cast_shadows = false;
        object.receive_shadows = false;
        object.stream_geometry = true;
        for (const auto* particle : batch)
            append_quad(*mesh, *particle, object.world, right, up, normal);
        object.mesh = std::move(mesh);
        objects.push_back(std::move(object));
    }
    scene.objects.insert(scene.objects.end(), std::make_move_iterator(objects.begin()), std::make_move_iterator(objects.end()));
}
}
