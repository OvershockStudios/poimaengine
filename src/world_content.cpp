// SPDX-License-Identifier: Apache-2.0
#include "world_content.hpp"

#include "asset_provenance.hpp"
#include "asset_store.hpp"
#include "particle_emitter_json.hpp"
#include "particle_scene.hpp"
#include "poima/snow.hpp"
#include "surface_mark_profiles.hpp"
#include "world_model_assets.hpp"
#include "world_region_assets.hpp"
#include "world_runtime_definition.hpp"
#include "world_storage.hpp"

#include <array>
#include <cstddef>
#include <exception>
#include <fstream>
#include <map>
#include <memory>
#include <set>
#include <string_view>
#include <utility>
#include <vector>

namespace poima::world_detail {
namespace {

template<class LoadImage>
std::map<std::string, RuntimeSurfaceMarkProfile> resolve_surface_mark_profiles(
    const Json& document, LoadImage&& load_image) {
    std::map<std::string, RuntimeSurfaceMarkProfile> profiles;
    const auto catalog=document.find("surface_mark_profiles");
    if(catalog==document.end())return profiles;
    for(const auto& [id,profile]:catalog->items()) {
        const auto& mask=profile.at("mask").get_ref<const std::string&>();
        try {
            auto image=load_image(mask);
            surface_mark_profiles::validate_image(*image);
            profiles.emplace(id,RuntimeSurfaceMarkProfile{mask,std::move(image)});
        } catch(const fs::filesystem_error&) {
            throw Error(-32050,"Cannot read cooked surface mark mask "+mask+" for profile "+id+".");
        } catch(const std::exception& error) {
            throw Error(-32050,"Surface mark profile "+id+" mask "+mask+": "+error.what());
        }
    }
    return profiles;
}

std::vector<provenance::Loaded> read_provenance_binding(const fs::path& directory,
    const std::string& asset, const Json& records, bool check_cooked) {
    std::vector<provenance::Loaded> result;
    std::string kind;
    try {
        for(const auto& id:records) {
            auto record=provenance::read(directory,id.get<std::string>());
            require(record.record.at("asset")==asset,"Provenance record names a different asset.");
            const auto current=record.record.at("kind").get<std::string>();
            require(kind.empty() || kind==current,"One asset's provenance records must have the same cooked kind.");
            kind=current;
            result.push_back(std::move(record));
        }
    }catch(const Error&) {throw;}
    catch(const fs::filesystem_error&) {throw Error(-32050,"Asset provenance filesystem operation failed.");}
    catch(const std::exception& error) {throw Error(-32050,asset_diagnostic(error.what()));}
    if(check_cooked && !kind.empty())validate_provenance_asset(directory,asset,kind);
    return result;
}

void freeze_provenance(const Json& source, const fs::path& directory, WorldPackageContent& package) {
    if(!source.contains("asset_provenance") || source.at("asset_provenance").empty())return;
    std::map<std::string,std::string> active;
    for(const auto& asset:package.assets) {
        const auto dot=asset.filename.find('.');
        const auto extension=asset.filename.substr(dot);
        if(extension==".pwater")continue; // Generated configuration with terrain identity in the artifact.
        active[asset.sha256]=extension==".pimage" ? "image" :
            extension==".pmodel" ? "model" : extension==".paudio" ? "audio" : "navigation";
    }
    std::map<std::string, WorldPackageAsset> inventory;
    std::size_t bytes=0;
    std::string credits="Poima asset credits\n\n"
        "These are caller-declared source and license records.\n"
        "All explicitly selected records are retained, including mappings to assets not used by this world.\n"
        "File hashes identify bytes; they do not establish authorship or permission.\n";
    for(const auto& [asset,ids]:source.at("asset_provenance").items()) {
        auto records=read_provenance_binding(directory,asset,ids,false);
        credits+="\nAsset: "+asset+"\n";
        for(const auto& loaded:records) {
            const auto& metadata=loaded.record;
            if(const auto used=active.find(asset);used!=active.end())
                require(metadata.at("kind")==used->second,"Provenance kind differs from the referenced cooked asset.",-32050);
            require(loaded.bytes<=max_document_bytes-bytes,"Frozen provenance records exceed16MiB.",-32050);
            bytes+=loaded.bytes;
            inventory.emplace(loaded.id,WorldPackageAsset{loaded.id+".pprov",loaded.id,static_cast<std::uint64_t>(loaded.bytes)});
            credits+="Record: "+loaded.id+"\nTitle: "+metadata.at("title").get<std::string>()+
                "\nCreator: "+metadata.at("creator").get<std::string>()+"\nKind: "+metadata.at("kind").get<std::string>()+"\n";
            if(metadata.contains("source"))credits+="Source: "+metadata.at("source").get<std::string>()+"\n";
            credits+="License: "+metadata.at("license").at("identifier").get<std::string>()+"\n"+
                metadata.at("license").at("notice").get<std::string>()+"\n";
            require(credits.size()<=max_document_bytes,"Asset credits exceed16MiB.",-32050);
        }
    }
    for(auto& [id,record]:inventory) {
        (void)id;
        package.provenance_records.push_back(std::move(record));
    }
    package.asset_credits=std::move(credits);
}

} // namespace

void validate_provenance_asset(const fs::path& directory, const std::string& asset, const std::string& kind) {
    try {
        if(kind=="image")(void)read_image_asset(directory,asset);
        else if(kind=="model")(void)read_model_asset(directory,asset);
        else if(kind=="audio")(void)read_audio_asset(directory,asset);
        else if(kind=="navigation")(void)read_navigation_package(directory, asset);
        else throw Error(-32602,"Unknown provenance asset kind.");
    }catch(const Error&) {throw;}
    catch(const fs::filesystem_error&) {throw Error(-32050,"Asset provenance filesystem operation failed.");}
    catch(const std::exception& error) {throw Error(-32050,asset_diagnostic(error.what()));}
}

void validate_provenance_binding(const fs::path& directory, const std::string& asset, const Json& records) {
    (void)read_provenance_binding(directory,asset,records,true);
}

void resolve_ui_images(ui::Definition& elements, const fs::path& directory, ModelCache& assets) {
    std::set<std::string> seen;
    std::size_t bytes=0;
    for(auto& element:elements) {
        if(!element.style || !element.style->image)continue;
        auto& image=*element.style->image;
        try {
            const bool first=seen.insert(image.asset).second;
            require(seen.size()<=ui::max_images,"UI exceeds the 32-image budget.",-32050);
            image.texture=assets.image(directory,image.asset);
            require(image.texture->format==TextureFormat::rgba8,"UI images require RGBA8.",-32050);
            require(image.texture->srgb && !image.texture->mips.empty(),
                "UI images require a cooked sRGB texture.",-32050);
            const auto& mip=image.texture->mips.front();
            if(image.slice_insets_px) {
                const auto [top,right,bottom,left]=*image.slice_insets_px;
                require(left+right<mip.width && top+bottom<mip.height,
                    "UI slice insets must leave a positive center in the source image.",-32050);
            }
            if(first) {
                require(mip.width<=ui::max_image_side && mip.height<=ui::max_image_side && mip.rgba.size()<=ui::max_image_bytes-bytes,
                    "UI image extent or 16 MiB base-level budget exceeded.",-32050);
                bytes+=mip.rgba.size();
            }
        } catch(const std::exception& error) {
            throw Error(-32050,"UI image "+image.asset+" for element "+element.id+": "+error.what());
        }
    }
}

void validate_bc7_edits(const Json& document, const fs::path& directory,
    const std::set<std::string>& entities, const std::set<std::string>& templates, const std::set<std::string>& ui) {
    // Preserve existing transaction behavior for unrelated or unavailable
    // legacy assets. Identify BC7 cheaply here and fully open supported
    // bindings through the ordinary checked mesh and image loaders.
    std::map<std::string,bool> formats;
    const auto bc7=[&](const Json& hash) {
        const auto& id=hash.get_ref<const std::string&>();
        auto [found,inserted]=formats.try_emplace(id,false);
        if(inserted) {
            try {
                std::ifstream input(asset_package_path(directory,id,".pimage"),std::ios::binary);
                std::array<char,8> magic{};
                found->second=bool(input.read(magic.data(),magic.size())) &&
                    std::string_view(magic.data(),magic.size())=="POIMAI04";
            } catch(const std::runtime_error&) {}
        }
        return found->second;
    };
    ModelCache assets;
    const auto check_components=[&](const Json& components) {
        if(components.contains("PbrTextures")) {
            for(const auto& [slot,ref]:components.at("PbrTextures").items()) {
                if(!ref.is_object() || !ref.contains("asset") || !bc7(ref.at("asset")))continue;
                require(!ref.contains("image"),"BC7 images are standalone and cannot use an embedded image index.",-32050);
                require(slot=="base_color","BC7 images require an opaque PBR base color slot.",-32050);
                const auto mesh=resolve_mesh_component(components,directory,assets);
                require(mesh.has_value(),"BC7 base color requires a PBR drawable.",-32050);
            }
        }
        if(components.contains("StaticMesh")) {
            const auto& mesh=components.at("StaticMesh");
            if(mesh.contains("surface_layer")) {
                const auto& layer=mesh.at("surface_layer");
                for(const auto* map:{"base_color","orm","normal","mask"})
                    if(layer.contains(map))require(!bc7(layer.at(map)),"Surface layer images require RGBA8.",-32050);
            }
            if(mesh.contains("displacement"))
                require(!bc7(mesh.at("displacement").at("texture")),"Displacement images require RGBA8.",-32050);
        }
        if(components.contains("ParticleEmitter") && components.at("ParticleEmitter").contains("sprite"))
            require(!bc7(components.at("ParticleEmitter").at("sprite").at("texture")),
                "Particle sprites require RGBA8.",-32050);
    };
    for(const auto& id:entities)
        if(document.at("entities").contains(id))check_components(document.at("entities").at(id).at("components"));
    for(const auto& id:templates) {
        if(!document.at("templates").contains(id))continue;
        const auto& item=document.at("templates").at(id);
        if(item.contains("entities"))
            for(const auto& member:item.at("entities"))check_components(member.at("components"));
        else check_components(item.at("components"));
    }
    for(const auto& id:ui) {
        if(!document.at("ui").contains(id))continue;
        const auto& element=document.at("ui").at(id);
        if(element.contains("style") && element.at("style").contains("image"))
            require(!bc7(element.at("style").at("image").at("asset")),"UI images require RGBA8.",-32050);
    }
}

void validate_surface_mark_assets(const Json& document, const fs::path& directory) {
    ModelCache assets;
    (void)resolve_surface_mark_profiles(document,[&](const auto& id) { return assets.image(directory,id); });
}

FrozenContent freeze_world_content(const Json& source, const fs::path& directory,
    WaterPortValidation water_ports) {
    WorldPackageContent result;
    result.revision=revision(source.at("revision"));
    std::map<std::string, WorldPackageAsset> files;
    ModelCache assets;
    AudioCache audio;
    std::map<std::string, LoadedPostEffect> post_effects;
    std::map<std::string, std::shared_ptr<const TextureImage>> sprite_textures;
    std::size_t sprite_base_bytes=0;
    auto add=[&](const std::string& id,const char* extension,std::size_t bytes) {
        const auto filename=id+extension;
        files.emplace(filename,WorldPackageAsset{filename,id,static_cast<std::uint64_t>(bytes)});
    };
    auto model=[&](const std::string& id) {
        try {
            const auto value=assets.get(directory,id);
            add(id,".pmodel",assets.models.at(id).bytes);
            result.needs_model_vertex_colors |= std::ranges::any_of(value->primitives, [](const auto& primitive) {
                return primitive->vertex_color_role != VertexColorRole::none;
            });
            return value;
        } catch(const Error&) { throw; }
        catch(const std::exception& error) { throw Error(-32050,error.what()); }
    };
    auto image=[&](const std::string& id) {
        const auto value=assets.image(directory,id);
        result.needs_alpha_coverage_images|=value->alpha_coverage_threshold!=0;
        result.needs_normal_variance_images|=value->normal_variance;
        result.needs_bc7_material_images|=value->format==TextureFormat::bc7_srgb;
        add(id,".pimage",assets.images.at(id).bytes);
        return value;
    };
    std::set<std::string,std::less<>> particle_water_ports,audio_water_ports;
    auto collect_particle_emitter=[&](const Json& emitter) {
        result.needs_particles=true;
        // Frozen world JSON carries explicit zero too, which older parsers reject.
        if(emitter.contains("inherit_velocity"))result.needs_particle_velocity_inheritance=true;
        if(emitter.contains("emission_toggle_action"))result.needs_particle_emission_toggle=true;
        if(emitter.contains("wind_response_s_inv"))result.needs_particle_weather_wind=true;
        if(emitter.contains("surface_collision"))result.needs_particle_collisions=true;
        if(emitter.contains("water_contact"))result.needs_particle_water_contact=true;
        if (emitter.contains("water_flow")) {
            const auto flow=parse_particle_emitter(emitter).water_flow.value();
            particle_water_ports.insert(flow.port);
        }
        if(emitter.contains("impact_burst")) {
            result.needs_particle_impact_bursts=true;
            if(emitter.at("impact_burst").contains("by_surface"))result.needs_collision_surfaces=true;
        }
        if(emitter.contains("impact_mark")) {
            result.needs_particle_impact_marks=true;
            if(emitter.at("impact_mark").contains("by_surface"))result.needs_collision_surfaces=true;
        }
        const auto sprite=emitter.find("sprite");
        if(sprite==emitter.end())return;
        result.needs_sprite_particles=true;
        if(emitter.contains("ribbon"))result.needs_particle_ribbons=true;
        if(sprite->contains("spotlight"))result.needs_particle_spotlights=true;
        if(sprite->contains("tint_over_life"))result.needs_particle_tint_gradients=true;
        const auto& id=sprite->at("texture").get_ref<const std::string&>();
        try {
            auto texture=sprite_textures.find(id);
            if(texture==sprite_textures.end()) {
                require(sprite_textures.size()<max_scene_particle_sprite_textures,
                    "Particle sprites exceed the 16-texture budget.",-32050);
                const auto cooked=image(id);
                const auto bytes=particles::sprite_texture_base_bytes(*cooked);
                require(bytes<=max_scene_particle_sprite_texture_bytes-sprite_base_bytes,
                    "Particle sprites exceed the 16 MiB base-level budget.",-32050);
                sprite_base_bytes+=bytes;
                texture=sprite_textures.emplace(id,cooked).first;
            }
            if(sprite->contains("flipbook")) {
                const auto style=parse_particle_emitter(emitter);
                particles::validate_sprite_flipbook(*style.sprite->flipbook,texture->second->mips.front());
            }
        } catch(const std::exception& error) {
            throw Error(-32050,"Particle sprite texture "+id+": "+error.what());
        }
    };
    // Only active component references are dependencies. Receipt/history
    // payloads may mention retired assets and are deliberately not scanned.
    auto collect_components=[&](const Json& components) {
        if(components.contains("AnimationRig") && components.at("AnimationRig").contains("ik"))
            for(const auto& chain:components.at("AnimationRig").at("ik"))
                if(chain.contains("footsteps")) {
                    result.needs_planted_footsteps=true;
                    result.needs_footstep_release_audio|=chain.at("footsteps").contains("release");
                }
        if(components.contains("ParticleEmitter"))collect_particle_emitter(components.at("ParticleEmitter"));
        if(components.contains("BoxCollider") && components.at("BoxCollider").contains("buoyancy"))
            result.needs_water_buoyancy=true;
        for(const auto* type:{"BoxCollider","MeshCollider"})
            if(components.contains(type) && components.at(type).contains("surface"))result.needs_collision_surfaces=true;
        if(components.contains("Camera") && components.at("Camera").contains("focus_target"))result.needs_depth_of_field=true;
        if(components.contains("PbrMaterial") && components.at("PbrMaterial").value("diffuse_transmission",0.0)>0)
            result.needs_diffuse_transmission=true;
        for(const auto* type:{"StaticMesh","SkinnedMesh","AnimationRig","MeshCollider"})if(components.contains(type)) {
            const auto& ref=components.at(type);
            const auto value=model(ref.at("asset").get<std::string>());
            if(type==std::string_view("StaticMesh") && ref.contains("foliage_motion")) {
                result.needs_foliage_motion=true;
                result.needs_foliage_water_current|=ref.at("foliage_motion").contains("current");
                result.needs_foliage_weather_wind|=ref.at("foliage_motion").contains("weather_wind");
            }
            if(type==std::string_view("StaticMesh") && ref.contains("displacement")) {
                const auto height=image(ref.at("displacement").at("texture").get<std::string>());
                require(!height->srgb,"Displacement requires a linear height texture.",-32050);
                result.needs_material_displacement=true;
            }
            if(type==std::string_view("StaticMesh") && ref.contains("surface_layer")) {
                const auto& layer=ref.at("surface_layer");
                for(const auto* slot:{"base_color","orm","normal","mask"})if(layer.contains(slot)) {
                    const auto map=image(layer.at(slot).get<std::string>());
                    require(map->format==TextureFormat::rgba8,"Surface layer images require RGBA8.",-32050);
                    require(map->srgb==(std::string_view(slot)=="base_color"),"Surface layer image has the wrong color space.",-32050);
                    require(!map->normal_variance || std::string_view(slot)=="normal",
                        "Normal variance images require a normal map slot.",-32050);
                }
                result.needs_surface_layer=true;
                result.needs_surface_layer_triplanar|=layer.contains("projection") && layer.at("projection")=="triplanar";
            }
            if(type==std::string_view("StaticMesh") && ref.contains("lods")) {
                result.needs_mesh_lod=true;
                result.needs_mesh_lod_anchor|=ref.contains("lod_anchor");
                for(const auto& lod:ref.at("lods"))(void)model(lod.at("asset").get_ref<const std::string&>());
            }
            if(ref.contains("primitive"))
                require(revision(ref.at("primitive"))<value->primitives.size(),"Package mesh primitive index does not exist.",-32050);
            if(ref.contains("clip") && !ref.at("clip").is_null())
                require(revision(ref.at("clip"))<value->animations.size(),"Package animation clip index does not exist.",-32050);
        }
        if(components.contains("PbrTextures")) {
            const auto& textures=components.at("PbrTextures");
            const std::array<const char*,5> names{"base_color","metallic_roughness","emissive","occlusion","normal"};
            for(std::size_t slot=0;slot<names.size();++slot)if(textures.contains(names[slot]) && !textures.at(names[slot]).is_null()) {
                const auto& ref=textures.at(names[slot]);
                std::shared_ptr<const TextureImage> value;
                if(ref.contains("image")) {
                    const auto source_model=model(ref.at("asset").get<std::string>());
                    const auto index=revision(ref.at("image"));
                    require(index<source_model->images.size(),"Package texture image index does not exist.",-32050);
                    value=source_model->images[static_cast<std::size_t>(index)];
                } else value=image(ref.at("asset").get<std::string>());
                require(value->format==TextureFormat::rgba8 || slot==0,
                    "BC7 images require an opaque PBR base color slot.",-32050);
                require(value->srgb==(slot==0 || slot==2),"Package texture color space does not match its material slot.",-32050);
                require(!value->normal_variance || slot==4,"Normal variance images require a normal map slot.",-32050);
                if(value->format==TextureFormat::bc7_srgb) {
                    const auto mesh=resolve_mesh_component(components,directory,assets);
                    require(mesh.has_value(),"BC7 base color requires a PBR drawable.",-32050);
                }
            }
        }
        if(components.contains("AudioEmitter")) {
            result.needs_audio=true;
            const auto& emitter=components.at("AudioEmitter");
            result.needs_audio_bus_ducking|=emitter.contains("ducking");
            result.needs_audio_foliage_rustle|=emitter.contains("foliage_rustle");
            result.needs_audio_rain_gain|=emitter.contains("rain_gain");
            result.needs_audio_listener_depth_gain|=emitter.contains("listener_depth_gain");
            result.needs_audio_listener_room_gain|=emitter.contains("listener_room_gain");
            result.needs_audio_emitter_concurrency|=emitter.contains("max_presented_voices");
            if (emitter.contains("water_flow"))
                audio_water_ports.insert(emitter.at("water_flow").at("port").get<std::string>());
            const auto id=emitter.at("asset").get<std::string>();
            if(!files.contains(id+".paudio")) {
                (void)audio.get(directory,id);
                add(id,".paudio",audio.clips.at(id).bytes);
            }
        }
        if(components.contains("AudioRoom")) {
            result.needs_audio=true;
            result.needs_audio_room_reverb=true;
            result.needs_audio_room_listener_fade|=components.at("AudioRoom").contains("listener_fade_m");
        }
        if(components.contains("AudioPortal")) {
            result.needs_audio=true;
            result.needs_audio_portals=true;
        }
        if(components.contains("LightingEnvironment")) {
            const auto& environment=components.at("LightingEnvironment");
            if(environment.value("geometric_specular_aa",0.0f)>0)result.needs_geometric_specular_aa=true;
            if(environment.contains("output_grade"))result.needs_output_grade=true;
            if(environment.contains("tone_mapper"))result.needs_tone_mapping=true;
            if(environment.value("tone_mapper",std::string{})=="aces2_sdr")result.needs_tone_mapping_aces2_sdr=true;
            if(environment.contains("auto_exposure"))result.needs_auto_exposure=true;
            if(environment.contains("atmosphere")) {
                const auto& atmosphere=environment.at("atmosphere");
                result.needs_atmosphere_sky=true;
                if(atmosphere.contains("planet_center_m"))result.needs_orbital_atmosphere=true;
                if(atmosphere.value("water_reflection",false))result.needs_water_atmosphere_reflection=true;
                if(atmosphere.contains("aerial_perspective_m"))result.needs_aerial_perspective=true;
                if(atmosphere.contains("clouds")) {
                    result.needs_volumetric_clouds=true;
                    if(atmosphere.at("clouds").contains("shadow_strength"))result.needs_cloud_shadows=true;
                    if(atmosphere.at("clouds").contains("depth_composition"))result.needs_cloud_depth_composition=true;
                }
            }
            if(environment.contains("screen_reflections"))result.needs_screen_reflections=true;
            if(environment.contains("screen_contact_shadows"))result.needs_screen_contact_shadows=true;
            if(environment.contains("irradiance_volumes")) {
                result.needs_irradiance_volumes=true;
                for(const auto& room:environment.at("irradiance_volumes"))
                    result.needs_solar_irradiance|=room.contains("solar");
            }
            if(environment.contains("screen_diffuse_bounce")) {
                const auto& bounce=environment.at("screen_diffuse_bounce");
                result.needs_screen_diffuse_bounce=true;
                if(bounce.contains("resolution") && bounce.at("resolution")=="half")
                    result.needs_screen_diffuse_bounce_half_resolution=true;
            }
            if(environment.contains("depth_of_field"))result.needs_depth_of_field=true;
            if(environment.contains("height_fog"))result.needs_height_fog=true;
            if(environment.contains("post_effect")) {
                const auto& digest=environment.at("post_effect").get_ref<const std::string&>();
                if(!post_effects.contains(digest)) {
                    auto loaded=load_post_effect_asset(directory, digest);
                    add(digest,".poimapost",loaded.bytes);
                    post_effects.emplace(digest,std::move(loaded));
                }
            }
        }
    };
    for(const auto& entity:source.at("entities"))collect_components(entity.at("components"));
    if(source.contains("templates"))for(const auto& recipe:source.at("templates")) {
        if(recipe.contains("entities"))for(const auto& member:recipe.at("entities"))collect_components(member.at("components"));
        else collect_components(recipe.at("components"));
    }
    // Includes mesh/UV/material compatibility, complete rig ownership,
    // weighted primitive bindings and enabled-audio aggregate limits.
    auto definition=resolve_runtime_definition(source, directory, assets, AuthoredRuntimeView::complete, &audio, &post_effects);
    definition.particle_sprite_textures=std::move(sprite_textures);
    definition.surface_mark_profiles=resolve_surface_mark_profiles(source,image);
    component_checked([&]{ validate_runtime_footprint_surfaces(definition); });
    component_checked([&]{ validate_runtime_surface_wetness(definition); });
    result.needs_surface_mark_masks=!definition.surface_mark_profiles.empty();
    resolve_ui_images(definition.ui,directory,assets);
    for(const auto& element:definition.ui)if(element.style && element.style->image)
        (void)image(element.style->image->asset);
    if(source.contains("navigation")) {
        auto checked=resolve_navigation_binding(source, directory);
        definition.navigation=checked.definition;
        result.needs_navigation=true;
        add(checked.definition.asset,".pnav",checked.bytes);
    }
    if(source.contains("water")) {
        auto [asset, bytes]=resolve_water_binding(source, directory);
        add(asset.definition.plan_sha256,".pwater",bytes);
        result.needs_water_rain=!asset.definition.rain_cells.empty();
        result.needs_water_ripples=asset.definition.surface_ripples.has_value();
        result.needs_water_wave_layers=!asset.definition.surface_wave_layers.empty();
        result.needs_water_listener_audio=asset.definition.listener_audio.has_value();
        result.needs_water_optics=asset.definition.optics.has_value();
        result.needs_water_refraction=asset.definition.optics && asset.definition.optics->refraction;
        result.needs_water_screen_space_underwater_tir=asset.definition.optics &&
            asset.definition.optics->screen_space_underwater_tir;
        result.needs_water_caustics=asset.definition.optics && asset.definition.optics->caustics_strength>0;
        result.needs_water_shore_foam=asset.definition.optics && asset.definition.optics->shore_foam.has_value();
        result.needs_water_foam_bathymetry=bool(asset.definition.foam_bed);
        result.needs_water_foam_transport=asset.definition.foam_transport.has_value();
        result.needs_water_continuous_surface=asset.definition.optics &&
            asset.definition.optics->continuous_surface.has_value();
        result.needs_water_foam_surface=asset.definition.optics && asset.definition.optics->foam_surface.has_value();
        result.needs_water_terrain_fit=asset.definition.optics && asset.definition.optics->follow_terrain;
        result.needs_water_surface_swell=!asset.definition.surface_swell.empty();
        result.needs_water_currents=asset.definition.currents.has_value();
        result.needs_water_surface_wakes=asset.definition.surface_wakes.has_value();
        result.needs_water_body_displacement=asset.definition.body_displacement.has_value();
        result.needs_water_storage=asset.definition.storage.has_value();
        result.needs_water_reservoirs=asset.definition.storage && water::has_placed_reservoirs(*asset.definition.storage);
        result.needs_water_overflow=asset.definition.storage && water::has_overflow(*asset.definition.storage);
        result.needs_water_sheets=asset.definition.storage && water::has_water_sheets(*asset.definition.storage);
        result.needs_water_sheet_aeration=asset.definition.storage && water::has_sheet_aeration(*asset.definition.storage);
        result.needs_water_impact_foam=asset.definition.storage && water::has_impact_foam(*asset.definition.storage);
        result.needs_water_swell_variation=asset.definition.swell_variation.has_value();
        result.needs_water_rough_reflection=asset.definition.optics && asset.definition.optics->reflection_roughness.has_value();
        result.needs_water_solar_scattering=asset.definition.optics && asset.definition.optics->solar_scattering.has_value();
        result.needs_water_sun_shafts=asset.definition.optics && asset.definition.optics->sun_shafts>0;
        result.needs_water_offshore=asset.definition.optics && asset.definition.optics->offshore.has_value();
        definition.water=std::move(asset.definition);
    }
    result.needs_particle_water_flow=!particle_water_ports.empty();
    result.needs_audio_water_flow=!audio_water_ports.empty();
    if(water_ports==WaterPortValidation::require_resolved) {
        const auto has_port=[&](const auto& name) {
            return definition.water && definition.water->storage &&
                std::ranges::any_of(definition.water->storage->ports,[&](const auto& port){return port.id==name;});
        };
        for(const auto& name:particle_water_ports)
            require(has_port(name),"Water-driven particle emitter references an unknown storage port: "+name+".",-32050);
        for(const auto& name:audio_water_ports)
            require(has_port(name),"Water-driven audio references an unknown storage port: "+name+".",-32050);
    }
    if(definition.snow) {
        component_checked([&]{(void)snow::Region(definition);});
        const auto& west=source.at("entities").at(definition.snow->tiles[0]).at("components").at("StaticMesh");
        result.needs_snow_material_displacement=west.contains("displacement");
    }
    result.needs_snow_water=definition.snow.has_value() && definition.water.has_value();
    result.needs_physics_checkpoint=definition.physics_checkpoint;
    auto document=source;
    document["receipts"]=Json::array();
    document["retired_ids"]=Json::array();
    if(document.contains("retired_component_schemas"))document["retired_component_schemas"]=Json::array();
    if(document.contains("retired_template_ids"))document["retired_template_ids"]=Json::array();
    if(document.contains("retired_ui_ids"))document["retired_ui_ids"]=Json::array();
    result.document=document.dump(2)+'\n';
    for(auto& [filename,file]:files) {
        (void)filename;
        result.assets.push_back(std::move(file));
    }
    freeze_provenance(source,directory,result);

    auto identity=document;
    identity.erase("receipts");
    identity.erase("retired_ids");
    identity.erase("retired_component_schemas");
    identity.erase("retired_template_ids");
    identity.erase("retired_ui_ids");
    Json inventory=Json::array();
    for(const auto& f:result.assets)
        inventory.push_back({{"filename",f.filename},{"sha256",f.sha256},{"bytes",f.bytes}});
    Json content_identity={{"format","poima.runtime-content"},{"version",1},{"document",identity},{"assets",inventory}};
    if(!result.provenance_records.empty()) {
        Json records=Json::array();
        for(const auto& f:result.provenance_records)
            records.push_back({{"filename",f.filename},{"sha256",f.sha256},{"bytes",f.bytes}});
        content_identity["provenance_records"]=std::move(records);
        content_identity["asset_credits_sha256"]=content_hash(result.asset_credits);
    }
    const auto hash=content_hash(content_identity.dump());
    return {std::move(definition),std::move(result),std::move(document),hash};
}

} // namespace poima::world_detail
