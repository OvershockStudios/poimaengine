// SPDX-License-Identifier: Apache-2.0
#include "poima/animation.hpp"
#define CGLTF_IMPLEMENTATION
#include <cgltf/cgltf.h>
#include <nlohmann/json.hpp>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <map>
#include <numeric>
#include <set>
#include <stdexcept>

namespace poima {
namespace {
constexpr std::size_t max_bytes=128*1024*1024, max_vertices=1000000, max_indices=3000000;
void require(bool ok,const std::string& text) { if(!ok) throw std::runtime_error(text); }
struct AllocationBudget { std::size_t used=0; };
struct alignas(std::max_align_t) Allocation { std::size_t size; };
void* allocate(void* user,cgltf_size size) {
    auto& budget=*static_cast<AllocationBudget*>(user);
    if(size>max_bytes-budget.used) return nullptr;
    auto* result=static_cast<Allocation*>(std::malloc(sizeof(Allocation)+size));
    if(!result)return nullptr;
    result->size=size;budget.used+=size;return result+1;
}
void release(void* user,void* ptr) {
    if(!ptr)return;
    auto* allocation=static_cast<Allocation*>(ptr)-1;
    static_cast<AllocationBudget*>(user)->used-=allocation->size;std::free(allocation);
}
struct Files { std::filesystem::path root; std::size_t read=0; };
cgltf_result read_file(const cgltf_memory_options* memory,const cgltf_file_options* options,const char* text,cgltf_size* size,void** data) {
    try {
        auto& files=*static_cast<Files*>(options->user_data);
        const auto path=std::filesystem::weakly_canonical(std::filesystem::path(std::u8string(reinterpret_cast<const char8_t*>(text))));
        const auto relative=path.lexically_relative(files.root);
        if(relative.empty() || relative.is_absolute() || *relative.begin()=="..")return cgltf_result_io_error;
        const auto bytes=std::filesystem::file_size(path);
        if(bytes>max_bytes-files.read || (*size && *size>bytes))return cgltf_result_io_error;
        const auto count=*size ? *size : static_cast<std::size_t>(bytes);
        auto* buffer=memory->alloc_func(memory->user_data,count);
        if(!buffer)return cgltf_result_out_of_memory;
        std::ifstream stream(path,std::ios::binary);
        if(!stream.read(static_cast<char*>(buffer),static_cast<std::streamsize>(count))) { memory->free_func(memory->user_data,buffer);return cgltf_result_io_error; }
        *size=count;*data=buffer;files.read+=count;return cgltf_result_success;
    } catch(...) { return cgltf_result_io_error; }
}
void release_file(const cgltf_memory_options* memory,const cgltf_file_options*,void* data) { memory->free_func(memory->user_data,data); }
std::vector<float> values(const cgltf_accessor* accessor,cgltf_type type,std::size_t count) {
    require(accessor && accessor->type==type && accessor->count==count,"glTF attribute type/count mismatch.");
    const auto components=cgltf_num_components(type);
    std::vector<float> result(count*components);
    require(cgltf_accessor_unpack_floats(accessor,result.data(),result.size())==result.size(),"Cannot unpack glTF attribute.");
    for(auto number:result)require(std::isfinite(number) && std::abs(number)<=1e9f,"glTF attribute contains an invalid number.");
    return result;
}
void normal(std::array<float,3>& n) {
    const double length=std::sqrt(double(n[0])*n[0]+double(n[1])*n[1]+double(n[2])*n[2]);
    require(length>1e-12 && std::isfinite(length),"glTF contains a zero normal or degenerate triangle.");
    for(auto& v:n)v=static_cast<float>(v/length);
}
void matrix_transform(const cgltf_node& source,ModelNode& node) {
    // glTF 2.0 section 3.5.3: matrix and TRS are mutually exclusive;
    // matrices must decompose as T * R * S without shear.
    require(!source.has_translation && !source.has_rotation && !source.has_scale,
        "glTF node cannot combine matrix and TRS properties.");
    const auto& m=source.matrix;
    for(float value:m)require(std::isfinite(value),"Invalid nonfinite glTF node matrix.");
    require(m[3]==0 && m[7]==0 && m[11]==0 && m[15]==1,
        "Perspective/non-affine glTF node matrices are not supported.");
    constexpr double tolerance=1e-6; // Normalized basis and relative column reconstruction.
    std::array<std::array<double,3>,3> columns{};
    for(std::size_t c=0;c<3;++c) {
        const double scale=std::hypot(double(m[c*4]),double(m[c*4+1]),double(m[c*4+2]));
        require(std::isfinite(scale) && scale>0 && scale<=1e9,
            "Singular/zero/out-of-range glTF matrix scales are not supported.");
        node.scale[c]=scale;
        for(std::size_t r=0;r<3;++r)columns[c][r]=m[c*4+r]/scale;
        node.position[c]=m[12+c];
    }
    for(std::size_t a=0;a<3;++a)for(std::size_t b=a+1;b<3;++b) {
        double dot=0;for(std::size_t r=0;r<3;++r)dot+=columns[a][r]*columns[b][r];
        require(std::abs(dot)<=tolerance,"Sheared glTF node matrices are not supported.");
    }
    const auto& x=columns[0];const auto& y=columns[1];const auto& z=columns[2];
    const double determinant=x[0]*(y[1]*z[2]-y[2]*z[1])-y[0]*(x[1]*z[2]-x[2]*z[1])+z[0]*(x[1]*y[2]-x[2]*y[1]);
    require(determinant>0 && std::abs(determinant-1)<=3*tolerance,
        "Mirrored/non-orthonormal glTF node matrices are not supported.");
    // Largest diagonal branches avoid division by a vanishing quaternion W
    // for 180-degree rotations. Columns are rotation matrix columns.
    auto& q=node.rotation;const double trace=x[0]+y[1]+z[2];
    if(trace>0) {
        const double s=2*std::sqrt(trace+1);
        q={(y[2]-z[1])/s,(z[0]-x[2])/s,(x[1]-y[0])/s,s/4};
    } else if(x[0]>=y[1] && x[0]>=z[2]) {
        const double s=2*std::sqrt(1+x[0]-y[1]-z[2]);
        q={s/4,(y[0]+x[1])/s,(z[0]+x[2])/s,(y[2]-z[1])/s};
    } else if(y[1]>=z[2]) {
        const double s=2*std::sqrt(1+y[1]-x[0]-z[2]);
        q={(y[0]+x[1])/s,s/4,(z[1]+y[2])/s,(z[0]-x[2])/s};
    } else {
        const double s=2*std::sqrt(1+z[2]-x[0]-y[1]);
        q={(z[0]+x[2])/s,(z[1]+y[2])/s,s/4,(x[1]-y[0])/s};
    }
    double norm=0;for(double value:q)norm+=value*value;
    require(std::isfinite(norm) && norm>0,"Cannot decompose glTF matrix rotation.");
    for(double& value:q)value/=std::sqrt(norm);
    const auto reconstructed=local_matrix(node.position,node.rotation,node.scale);
    for(std::size_t c=0;c<3;++c)for(std::size_t r=0;r<3;++r)
        require(std::abs(reconstructed[c*4+r]-m[c*4+r])<=tolerance*node.scale[c],
            "glTF matrix TRS reconstruction exceeds tolerance.");
}
std::string image_bytes(const cgltf_image& image,const cgltf_options& options,Files& files) {
    require(!image.mime_type || std::string(image.mime_type)=="image/png" || std::string(image.mime_type)=="image/jpeg","Unsupported glTF image MIME type.");
    if(image.buffer_view) {
        const auto& view=*image.buffer_view;
        require(!image.uri && !view.has_meshopt_compression && view.size<=32*1024*1024,"Invalid/excessive embedded image.");
        const auto* data=cgltf_buffer_view_data(&view);require(data!=nullptr,"Missing image buffer data.");
        return {reinterpret_cast<const char*>(data),view.size};
    }
    require(image.uri!=nullptr,"glTF texture has no image source.");
    std::string uri=image.uri;
    if(uri.starts_with("data:")) {
        const auto comma=uri.find(',');require(comma!=std::string::npos,"Invalid image data URI.");
        const auto prefix=uri.substr(0,comma);
        require(prefix=="data:image/png;base64" || prefix=="data:image/jpeg;base64","Only base64 PNG/JPEG image data URIs are supported.");
        const auto text=std::string_view(uri).substr(comma+1);
        require(text.size()%4==0 && text.size()/4*3<=32*1024*1024,"Invalid/excessive image base64.");
        std::string result;result.reserve(text.size()/4*3);
        constexpr std::string_view alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        for(std::size_t i=0;i<text.size();i+=4) {
            unsigned value=0,padding=0;
            for(std::size_t k=0;k<4;++k) {
                value<<=6;
                if(text[i+k]=='=') { require(i+4==text.size() && k>=2,"Invalid image base64 padding.");++padding; }
                else { const auto digit=alphabet.find(text[i+k]);require(!padding && digit!=std::string_view::npos,"Invalid image base64 character.");value|=static_cast<unsigned>(digit); }
            }
            result+=static_cast<char>((value>>16)&255);if(padding<2)result+=static_cast<char>((value>>8)&255);if(!padding)result+=static_cast<char>(value&255);
        }
        return result;
    }
    require(uri.find(':')==std::string::npos && uri.find('?')==std::string::npos && uri.find('#')==std::string::npos,"Only local relative image URIs are supported.");
    uri.resize(cgltf_decode_uri(uri.data()));require(uri.find('\0')==std::string::npos,"Invalid image URI.");
    const auto relative=std::filesystem::path(std::u8string(reinterpret_cast<const char8_t*>(uri.c_str())));
    require(!relative.is_absolute(),"Image URI must be relative.");
    const auto path=(files.root/relative).u8string();cgltf_size size=0;void* data=nullptr;
    require(read_file(&options.memory,&options.file,reinterpret_cast<const char*>(path.c_str()),&size,&data)==cgltf_result_success,"Image unavailable, outside source directory, or over budget.");
    struct Cleanup { const cgltf_options& options;void* data;~Cleanup(){release_file(&options.memory,&options.file,data);} } cleanup{options,data};
    require(size<=32*1024*1024,"Encoded image exceeds 32 MiB.");return {static_cast<const char*>(data),size};
}
struct Images {
    const cgltf_options& options;Files& files;ModelAsset& model;
    std::map<std::pair<const cgltf_image*,bool>,std::shared_ptr<const TextureImage>> cache;
    std::size_t bytes=0;
    TextureMap get(const cgltf_texture_view& view,bool srgb) {
        TextureMap map;if(!view.texture)return map;
        require(view.texcoord==0 && !view.has_transform,"Only TEXCOORD_0 without KHR_texture_transform is supported.");
        const auto& texture=*view.texture;
        require(texture.image && !texture.has_basisu && !texture.has_webp,"Compressed/WebP texture extensions are not implemented.");
        const auto key=std::make_pair(texture.image,srgb);
        if(const auto found=cache.find(key);found!=cache.end())map.image=found->second;
        else {
            require(model.images.size()<256,"Model image limit exceeded.");
            const auto encoded=image_bytes(*texture.image,options,files);
            map.image=decode_texture(std::as_bytes(std::span(encoded.data(),encoded.size())),srgb);
            for(const auto& mip:map.image->mips) { require(mip.rgba.size()<=32*1024*1024-bytes,"Model texture mip bytes exceed 32 MiB.");bytes+=mip.rgba.size(); }
            cache.emplace(key,map.image);model.images.push_back(map.image);
        }
        if(texture.sampler) {
            const auto& sampler=*texture.sampler;map.wrap_s=sampler.wrap_s;map.wrap_t=sampler.wrap_t;
            if(sampler.min_filter)map.min_filter=sampler.min_filter;
            if(sampler.mag_filter)map.mag_filter=sampler.mag_filter;
        }
        require(valid_texture_sampler(map),"Invalid glTF sampler.");return map;
    }
};
// cgltf uses atof for numeric primitives and defaults unknown alphaMode to
// OPAQUE. Validate the selected new semantics against the original JSON first,
// with tokens charged to the existing import allocation budget, not a second
// unbounded document DOM. The parsed temporary is never the source artifact.
void material_alpha_json(cgltf_data& data,AllocationBudget& budget) {
    jsmn_parser parser{};jsmn_init(&parser);
    const auto size=data.json_size;const char* json=data.json;
    const int count=jsmn_parse(&parser,json,size,nullptr,0);
    require(count>0 && std::size_t(count)<=max_bytes/sizeof(jsmntok_t)-1,"Invalid/excessive glTF material JSON tokens.");
    auto* raw=static_cast<jsmntok_t*>(allocate(&budget,(std::size_t(count)+1)*sizeof(jsmntok_t)));
    require(raw!=nullptr,"glTF material JSON token budget exceeded.");
    const auto cleanup=[&](jsmntok_t* p){release(&budget,p);};
    std::unique_ptr<jsmntok_t,decltype(cleanup)> tokens(raw,cleanup);
    jsmn_init(&parser);require(jsmn_parse(&parser,json,size,raw,count)==count,"Invalid glTF material JSON.");raw[count].type=JSMN_UNDEFINED;
    const auto named=[&](int key,const char* text) {
        if(cgltf_json_strcmp(raw+key,reinterpret_cast<const std::uint8_t*>(json),text)==0)return true;
        const auto& token=raw[key];const auto length=token.end-token.start;
        // cgltf compares property names literally. Do not partially reinterpret
        // an escaped PBR object while it silently drops its texture bindings.
        if(length<=128 && std::string_view(json+token.start,static_cast<std::size_t>(length)).find('\\')!=std::string_view::npos) {
            const auto decoded=nlohmann::json::parse(json+token.start-1,json+token.end+1);
            require(decoded!=text,"Escaped glTF material property aliases are unsupported.");
        }
        return false;
    };
    const auto scalar=[&](int index) {
        const auto& token=raw[index];require(token.end>=token.start && token.end-token.start<=128,"Excessive glTF alpha scalar.");
        if(token.type==JSMN_STRING)return nlohmann::json::parse(json+token.start-1,json+token.end+1);
        require(token.type==JSMN_PRIMITIVE,"glTF alpha value must be scalar.");return nlohmann::json::parse(json+token.start,json+token.end);
    };
    const auto number=[&](int index,double maximum) {
        const auto value=scalar(index);require(value.is_number(),"glTF alpha values must be numeric, not bool/null/text.");
        const double v=value.get<double>();require(std::isfinite(v) && v>=0 && v<=maximum,"glTF alpha value exceeds its supported range.");return static_cast<float>(v);
    };
    const auto each=[&](int object,auto&& visit) {
        require(object>=0 && object<count && raw[object].type==JSMN_OBJECT,"Invalid glTF material object.");
        int key=object+1;
        for(int n=0;n<raw[object].size;++n) {
            require(key<count && raw[key].type==JSMN_STRING && key+1<count,"Invalid glTF material member.");
            const int value=key+1,next=cgltf_skip_json(raw,value);require(next>value && next<=count,"Invalid glTF material subtree.");visit(key,value);key=next;
        }
    };
    each(0,[&](int key,int array) {
        if(!named(key,"materials"))return;
        require(raw[array].type==JSMN_ARRAY && std::size_t(raw[array].size)==data.materials_count,"Invalid glTF material array.");
        int object=array+1;
        for(cgltf_size i=0;i<data.materials_count;++i) {
            unsigned seen=0;auto& target=data.materials[i];
            each(object,[&](int field,int value) {
                unsigned bit=named(field,"alphaMode") ? 1u : named(field,"alphaCutoff") ? 2u : named(field,"pbrMetallicRoughness") ? 4u : 0u;
                if(!bit)return;require(!(seen&bit),"Duplicate glTF alpha/material field.");seen|=bit;
                if(bit==1) {
                    const auto mode=scalar(value);require(mode.is_string(),"glTF alphaMode must be text.");
                    if(mode=="OPAQUE")target.alpha_mode=cgltf_alpha_mode_opaque;
                    else if(mode=="MASK")target.alpha_mode=cgltf_alpha_mode_mask;
                    else if(mode=="BLEND")target.alpha_mode=cgltf_alpha_mode_blend;
                    else require(false,"Unsupported glTF alphaMode.");
                }else if(bit==2)target.alpha_cutoff=number(value,max_material_alpha_cutoff);
                else {
                    bool factor_seen=false;each(value,[&](int factor,int values) {
                        if(!named(factor,"baseColorFactor"))return;
                        require(!factor_seen,"Duplicate glTF baseColorFactor.");factor_seen=true;
                        require(raw[values].type==JSMN_ARRAY && raw[values].size==4,"glTF baseColorFactor needs four numeric factors.");
                        for(int c=0;c<4;++c)target.pbr_metallic_roughness.base_color_factor[c]=number(values+1+c,1);
                    });
                }
            });
            object=cgltf_skip_json(raw,object);
        }
    });
}
PbrMaterial material(const cgltf_material* source) {
    PbrMaterial result;
    if(!source)return result;
    require(source->alpha_mode==cgltf_alpha_mode_opaque || source->alpha_mode==cgltf_alpha_mode_mask,"Unsupported glTF material: alpha blending is not implemented.");
    result.alpha_mode=source->alpha_mode==cgltf_alpha_mode_mask ? MaterialAlphaMode::mask : MaterialAlphaMode::opaque;
    result.alpha_cutoff=source->alpha_cutoff;
    require(!source->has_pbr_specular_glossiness && !source->has_clearcoat && !source->has_transmission && !source->has_volume &&
        !source->has_ior && !source->has_specular && !source->has_sheen && !source->has_emissive_strength && !source->has_iridescence &&
        !source->has_diffuse_transmission && !source->has_anisotropy && !source->has_dispersion && !source->unlit,
        "Unsupported glTF material extension; import would change its appearance.");
    if(source->has_pbr_metallic_roughness) {
        const auto& pbr=source->pbr_metallic_roughness;
        std::copy_n(pbr.base_color_factor,3,result.base_color.begin());result.metallic=pbr.metallic_factor;result.roughness=pbr.roughness_factor;
        result.opacity=pbr.base_color_factor[3];
    }
    std::copy_n(source->emissive_factor,3,result.emissive.begin());result.double_sided=source->double_sided!=0;
    for(auto x:result.base_color)require(std::isfinite(x) && x>=0 && x<=1,"Invalid glTF base color.");
    for(auto x:result.emissive)require(std::isfinite(x) && x>=0 && x<=1,"Invalid glTF emissive factor.");
    require(std::isfinite(result.metallic) && result.metallic>=0 && result.metallic<=1 && std::isfinite(result.roughness) && result.roughness>=0 && result.roughness<=1,"Invalid glTF metallic/roughness factor.");
    validate_pbr_material(result);
    return result;
}
}
std::shared_ptr<const ModelAsset> import_gltf(const std::filesystem::path& source,bool preserve_vertex_colors) {
    const auto path=std::filesystem::weakly_canonical(source);
    const auto size=std::filesystem::file_size(path);require(size>0 && size<=max_bytes,"glTF source exceeds the 128 MiB limit.");
    std::string bytes(static_cast<std::size_t>(size),'\0');std::ifstream stream(path,std::ios::binary);
    require(bool(stream.read(bytes.data(),static_cast<std::streamsize>(bytes.size()))),"Cannot read glTF source.");
    AllocationBudget budget;Files files{path.parent_path(),bytes.size()};
    cgltf_options options{};options.memory={allocate,release,&budget};options.file={read_file,release_file,&files};
    cgltf_data* raw=nullptr;
    require(cgltf_parse(&options,bytes.data(),bytes.size(),&raw)==cgltf_result_success,"glTF/GLB parse failed.");
    std::unique_ptr<cgltf_data,decltype(&cgltf_free)> data(raw,cgltf_free);
    material_alpha_json(*data,budget);
    require(data->nodes_count<=10000 && data->meshes_count<=10000 && data->accessors_count<=50000,"glTF metadata exceeds import limits.");
    require(data->extensions_required_count==0,"Required glTF extensions are not supported by the initial static importer.");
    require(data->skins_count<=max_model_skins && data->animations_count<=max_model_clips,"glTF skin/animation budget exceeded.");
    const auto utf8=path.u8string();
    require(cgltf_load_buffers(&options,data.get(),reinterpret_cast<const char*>(utf8.c_str()))==cgltf_result_success,"glTF buffers unavailable, outside source directory, or over budget.");
    require(cgltf_validate(data.get())==cgltf_result_success,"glTF accessor/hierarchy validation failed.");
    auto result=std::make_shared<ModelAsset>();Images images{options,files,*result,{},0};
    if(data->cameras_count || data->lights_count) result->diagnostics.push_back("Cameras/lights are not imported; geometry nodes are retained.");
    std::map<const cgltf_mesh*,std::vector<std::uint32_t>> meshes;
    std::size_t total_vertices=0,total_indices=0;
    for(std::size_t m=0;m<data->meshes_count;++m) {
        const auto& mesh=data->meshes[m];
        for(std::size_t p=0;p<mesh.primitives_count;++p) {
            const auto& primitive=mesh.primitives[p];
            require(result->primitives.size()<10000,"glTF primitive limit exceeded.");
            require(primitive.type==cgltf_primitive_type_triangles,"Only triangle-list glTF primitives are implemented.");
            require(!primitive.targets_count && !primitive.has_draco_mesh_compression,"Morph targets/compressed geometry are not implemented.");
            const cgltf_accessor *positions=nullptr,*normals=nullptr,*uv=nullptr,*tangents=nullptr,*joints=nullptr,*weights=nullptr,*colors=nullptr;
            for(std::size_t a=0;a<primitive.attributes_count;++a) {
                const auto& attribute=primitive.attributes[a];
                if(attribute.type==cgltf_attribute_type_position) positions=attribute.data;
                else if(attribute.type==cgltf_attribute_type_normal) normals=attribute.data;
                else if(attribute.type==cgltf_attribute_type_texcoord && attribute.index==0)uv=attribute.data;
                else if(attribute.type==cgltf_attribute_type_tangent)tangents=attribute.data;
                else if(attribute.type==cgltf_attribute_type_joints && attribute.index==0)joints=attribute.data;
                else if(attribute.type==cgltf_attribute_type_weights && attribute.index==0)weights=attribute.data;
                else if(preserve_vertex_colors && attribute.type==cgltf_attribute_type_color && attribute.index==0) {
                    require(!colors,"Duplicate glTF COLOR_0 attribute.");colors=attribute.data;
                } else require(false,"Unsupported vertex attribute (including colors/additional joint or UV sets).");
            }
            require(positions && positions->count>0 && positions->count<=max_vertices-total_vertices,"glTF vertex budget exceeded or POSITION missing.");
            const auto count=positions->count;
            const auto xyz=values(positions,cgltf_type_vec3,count);
            const auto n=normals ? values(normals,cgltf_type_vec3,count) : std::vector<float>{};
            const auto tex=uv ? values(uv,cgltf_type_vec2,count) : std::vector<float>{};
            require(!tangents || (normals && uv),"Authored tangents require NORMAL and TEXCOORD_0.");
            const auto tangent_values=tangents ? values(tangents,cgltf_type_vec4,count) : std::vector<float>{};
            auto cooked=std::make_shared<MeshAsset>();cooked->material=material(primitive.material);cooked->vertices.resize(count);cooked->has_uv=uv!=nullptr;
            if(colors) {
                require(!joints && !weights,"Preserved glTF vertex colors require rigid geometry.");
                const bool integer=colors->component_type==cgltf_component_type_r_8u ||
                    colors->component_type==cgltf_component_type_r_16u;
                require((integer && colors->normalized) ||
                    (colors->component_type==cgltf_component_type_r_32f && !colors->normalized),
                    "glTF COLOR_0 requires floats or normalized unsigned bytes/shorts.");
                require(colors->type==cgltf_type_vec3 || colors->type==cgltf_type_vec4,
                    "glTF COLOR_0 requires VEC3 or VEC4.");
                const auto lanes=colors->type==cgltf_type_vec3 ? 3u : 4u;
                const auto channels=values(colors,colors->type,count);
                cooked->colors.resize(count,{1,1,1,1});
                cooked->vertex_color_role=VertexColorRole::base_color;
                for(std::size_t v=0;v<count;++v) for(std::size_t lane=0;lane<lanes;++lane) {
                    const auto value=channels[v*lanes+lane];
                    require(value>=0 && value<=1,"glTF COLOR_0 is outside [0,1].");
                    cooked->colors[v][lane]=value;
                }
            }
            require(bool(joints)==bool(weights),"JOINTS_0 and WEIGHTS_0 must be supplied together.");
            if(joints) {
                require(!joints->normalized && (joints->component_type==cgltf_component_type_r_8u || joints->component_type==cgltf_component_type_r_16u),"JOINTS_0 must use unsigned byte/short integers.");
                const bool integer_weights=weights->component_type==cgltf_component_type_r_8u || weights->component_type==cgltf_component_type_r_16u;
                require((integer_weights && weights->normalized) || (weights->component_type==cgltf_component_type_r_32f && !weights->normalized),"WEIGHTS_0 must use floats or normalized unsigned byte/short values.");
                const auto ji=values(joints,cgltf_type_vec4,count),we=values(weights,cgltf_type_vec4,count);cooked->influences.resize(count);
                for(std::size_t v=0;v<count;++v) {
                    double sum=0;for(std::size_t k=0;k<4;++k) { const auto j=ji[v*4+k],w=we[v*4+k];require(j>=0 && j<max_skin_joints && std::floor(j)==j && w>=0 && w<=1,"Invalid vertex joint/weight.");cooked->influences[v].joints[k]=static_cast<std::uint16_t>(j);sum+=w; }
                    require(sum>0 && std::abs(sum-1)<=(integer_weights ? .02 : .0001),"Vertex weights must sum to one (within quantization tolerance).");
                    for(std::size_t k=0;k<4;++k)cooked->influences[v].weights[k]=static_cast<float>(we[v*4+k]/sum);
                }
            }
            if(const auto* source_material=primitive.material) {
                cooked->textures={images.get(source_material->pbr_metallic_roughness.base_color_texture,true),images.get(source_material->pbr_metallic_roughness.metallic_roughness_texture,false),
                    images.get(source_material->emissive_texture,true),images.get(source_material->occlusion_texture,false),images.get(source_material->normal_texture,false)};
                for(const auto& texture:cooked->textures)require(!texture.image || uv,"Textured primitives must provide TEXCOORD_0.");
                cooked->normal_scale=source_material->normal_texture.texture ? source_material->normal_texture.scale : 1.0f;
                require(std::isfinite(cooked->normal_scale) && cooked->normal_scale>=0 && cooked->normal_scale<=16,"Normal scale must be in [0,16].");
                cooked->occlusion_strength=source_material->occlusion_texture.texture ? source_material->occlusion_texture.scale : 1.0f;
                require(std::isfinite(cooked->occlusion_strength) && cooked->occlusion_strength>=0 && cooked->occlusion_strength<=1,"Invalid occlusion strength.");
            }
            for(std::size_t v=0;v<count;++v) {
                auto& vertex=cooked->vertices[v];std::copy_n(xyz.data()+v*3,3,vertex.position.begin());
                if(normals) { std::copy_n(n.data()+v*3,3,vertex.normal.begin());normal(vertex.normal); }
                if(uv)std::copy_n(tex.data()+v*2,2,vertex.uv.begin());
                if(tangents) { std::copy_n(tangent_values.data()+v*4,4,vertex.tangent.begin());require(valid_tangent(vertex),"Authored tangent must be unit, perpendicular to the normal and have handedness +/-1."); }
            }
            const auto index_count=primitive.indices ? primitive.indices->count : count;
            require(index_count>0 && index_count%3==0 && index_count<=max_indices-total_indices,"Invalid/excessive triangle index count.");
            cooked->indices.resize(index_count);
            if(primitive.indices) {
                require(!primitive.indices->is_sparse && primitive.indices->type==cgltf_type_scalar,"Sparse/non-scalar indices are not implemented.");
                require(cgltf_accessor_unpack_indices(primitive.indices,cooked->indices.data(),sizeof(std::uint32_t),index_count)==index_count,"Cannot unpack glTF indices.");
            } else std::iota(cooked->indices.begin(),cooked->indices.end(),0u);
            for(auto index:cooked->indices) require(index<count,"glTF index is out of range.");
            if(!normals) {
                require(index_count<=max_vertices-total_vertices,"Flat-normal expansion exceeds the vertex budget.");
                std::vector<MeshVertex> flat;flat.reserve(index_count);
                for(std::size_t i=0;i<index_count;i+=3) {
                    const auto a=cooked->vertices[cooked->indices[i]],b=cooked->vertices[cooked->indices[i+1]],c=cooked->vertices[cooked->indices[i+2]];
                    const std::array<float,3> u{b.position[0]-a.position[0],b.position[1]-a.position[1],b.position[2]-a.position[2]},v{c.position[0]-a.position[0],c.position[1]-a.position[1],c.position[2]-a.position[2]};
                    std::array<float,3> face{u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]};normal(face);
                    for(auto vertex:{a,b,c}) { vertex.normal=face;flat.push_back(vertex); }
                }
                if(!cooked->influences.empty()) { std::vector<SkinWeight> expanded;expanded.reserve(index_count);for(auto index:cooked->indices)expanded.push_back(cooked->influences[index]);cooked->influences=std::move(expanded); }
                if(!cooked->colors.empty()) {
                    std::vector<VertexColor> expanded;expanded.reserve(index_count);
                    for(auto index:cooked->indices)expanded.push_back(cooked->colors[index]);
                    cooked->colors=std::move(expanded);
                }
                cooked->vertices=std::move(flat);std::iota(cooked->indices.begin(),cooked->indices.end(),0u);
                result->diagnostics.push_back("Generated flat normals for primitive "+std::to_string(result->primitives.size())+".");
            }
            if(uv && !tangents) {
                const auto repaired=generate_tangents(*cooked,true);
                if(repaired)result->diagnostics.push_back("Generated orthogonal tangent fallback for "+std::to_string(repaired)+
                    " triangle corners without a normal map on primitive "+std::to_string(result->primitives.size())+".");
            }
            require(cooked->vertices.size()<=max_vertices-total_vertices,"Tangent expansion exceeds the model vertex budget.");
            total_vertices+=cooked->vertices.size();total_indices+=cooked->indices.size();
            meshes[&mesh].push_back(static_cast<std::uint32_t>(result->primitives.size()));result->primitives.push_back(cooked);
        }
    }
    require(!result->primitives.empty(),"glTF contains no renderable triangles.");
    for(std::size_t i=0;i<data->nodes_count;++i) {
        const auto& source_node=data->nodes[i];ModelNode node;
        node.name=source_node.name ? source_node.name : "Node "+std::to_string(i);require(node.name.size()<=256,"glTF node name exceeds 256 bytes.");
        if(node.name.empty())node.name="Node "+std::to_string(i);
        node.parent=source_node.parent ? static_cast<int>(source_node.parent-data->nodes) : -1;
        if(source_node.has_matrix) {
            matrix_transform(source_node,node);
            result->diagnostics.push_back("Decomposed matrix-authored node "+std::to_string(i)+" ("+node.name+") to TRS.");
        }
        else { std::copy_n(source_node.translation,3,node.position.begin());std::copy_n(source_node.rotation,4,node.rotation.begin());std::copy_n(source_node.scale,3,node.scale.begin()); }
        for(auto x:node.position)require(std::isfinite(x) && std::abs(x)<=1e9,"Invalid glTF translation.");
        for(auto x:node.scale)require(std::isfinite(x) && x>0 && x<=1e9,"Mirrored/zero/out-of-range node scales are not supported yet.");
        double norm=0;for(auto x:node.rotation) { require(std::isfinite(x),"Invalid glTF rotation.");norm+=x*x; }
        require(std::abs(norm-1)<1e-4,"glTF quaternion is not normalized.");for(auto& x:node.rotation)x/=std::sqrt(norm);
        if(source_node.mesh)node.primitives=meshes.at(source_node.mesh);
        if(source_node.skin)node.skin=static_cast<int>(source_node.skin-data->skins);
        result->nodes.push_back(std::move(node));
    }
    require(!result->nodes.empty(),"glTF has no scene nodes.");
    if(data->scene)for(std::size_t i=0;i<data->scene->nodes_count;++i)result->roots.push_back(static_cast<std::uint32_t>(data->scene->nodes[i]-data->nodes));
    else for(std::size_t i=0;i<result->nodes.size();++i)if(result->nodes[i].parent<0)result->roots.push_back(static_cast<std::uint32_t>(i));
    require(!result->roots.empty(),"glTF has no scene roots.");
    for(std::size_t i=0;i<data->skins_count;++i) {
        const auto& source_skin=data->skins[i];ModelSkin skin;skin.name=source_skin.name ? source_skin.name : "Skin "+std::to_string(i);
        require(source_skin.joints_count>=1 && source_skin.joints_count<=max_skin_joints,"Skin must have 1..256 joints.");skin.skeleton=source_skin.skeleton ? static_cast<int>(source_skin.skeleton-data->nodes) : -1;
        for(std::size_t j=0;j<source_skin.joints_count;++j)skin.joints.push_back(static_cast<std::uint32_t>(source_skin.joints[j]-data->nodes));
        skin.inverse_bind.assign(source_skin.joints_count,identity_matrix());
        if(source_skin.inverse_bind_matrices) {
            require(source_skin.inverse_bind_matrices->component_type==cgltf_component_type_r_32f && !source_skin.inverse_bind_matrices->normalized,"Inverse bind matrices require float components.");
            require(source_skin.inverse_bind_matrices->count>=source_skin.joints_count && source_skin.inverse_bind_matrices->count<=4096,"Inverse bind accessor count is outside the supported range.");
            const auto matrices=values(source_skin.inverse_bind_matrices,cgltf_type_mat4,source_skin.inverse_bind_matrices->count);
            for(std::size_t j=0;j<source_skin.joints_count;++j)std::copy_n(matrices.begin()+static_cast<std::ptrdiff_t>(j*16),16,skin.inverse_bind[j].begin());
        }
        result->skins.push_back(std::move(skin));
    }
    std::size_t channel_count=0,key_count=0;
    for(std::size_t i=0;i<data->animations_count;++i) {
        const auto& source_animation=data->animations[i];AnimationClip animation;animation.name=source_animation.name && *source_animation.name ? source_animation.name : "Animation "+std::to_string(i);
        channel_count+=source_animation.channels_count;require(channel_count<=max_animation_channels,"Animation channel budget exceeded.");
        for(std::size_t j=0;j<source_animation.channels_count;++j) {
            const auto& source_channel=source_animation.channels[j];require(source_channel.target_node && source_channel.sampler,"Animation requires a target node and sampler.");const auto& sampler=*source_channel.sampler;AnimationChannel channel;channel.node=static_cast<std::uint32_t>(source_channel.target_node-data->nodes);
            require(!source_channel.target_node->has_matrix,"glTF animation targets cannot use a matrix-authored transform.");
            switch(source_channel.target_path) {
                case cgltf_animation_path_type_translation:channel.path=AnimationPath::translation;break;
                case cgltf_animation_path_type_rotation:channel.path=AnimationPath::rotation;break;
                case cgltf_animation_path_type_scale:channel.path=AnimationPath::scale;break;
                default:throw std::runtime_error("Morph/extension animation channels are not implemented.");
            }
            switch(sampler.interpolation) {
                case cgltf_interpolation_type_step:channel.interpolation=AnimationInterpolation::step;break;
                case cgltf_interpolation_type_linear:channel.interpolation=AnimationInterpolation::linear;break;
                case cgltf_interpolation_type_cubic_spline:channel.interpolation=AnimationInterpolation::cubic;break;
                default:throw std::runtime_error("Invalid animation interpolation mode.");
            }
            require(sampler.input && sampler.output && sampler.input->component_type==cgltf_component_type_r_32f && !sampler.input->normalized && sampler.output->component_type==cgltf_component_type_r_32f && !sampler.output->normalized,"Animation keys/values must be floats.");
            key_count+=sampler.input->count;require(key_count<=max_animation_keys,"Animation key budget exceeded.");channel.times=values(sampler.input,cgltf_type_scalar,sampler.input->count);
            const auto count=channel.times.size()*(channel.interpolation==AnimationInterpolation::cubic ? 3 : 1);const auto components=channel.path==AnimationPath::rotation ? 4u : 3u;
            const auto samples=values(sampler.output,components==4 ? cgltf_type_vec4 : cgltf_type_vec3,count);channel.values.resize(count);
            for(std::size_t k=0;k<count;++k)std::copy_n(samples.begin()+static_cast<std::ptrdiff_t>(k*components),components,channel.values[k].begin());
            if(!channel.times.empty())animation.duration=std::max(animation.duration,double(channel.times.back()));
            animation.channels.push_back(std::move(channel));
        }
        result->animations.push_back(std::move(animation));
    }
    if(!result->skins.empty() || !result->animations.empty() || std::any_of(result->primitives.begin(),result->primitives.end(),[](const auto& mesh) { return !mesh->influences.empty(); }))result->package_version=4;
    if(std::any_of(result->primitives.begin(),result->primitives.end(),[](const auto& p) {
        return p->material.alpha_mode!=MaterialAlphaMode::opaque || p->material.opacity!=1 || p->material.alpha_cutoff!=.5f;
    }))result->package_version=5;
    if(std::any_of(result->primitives.begin(),result->primitives.end(),[](const auto& mesh) { return !mesh->colors.empty(); }))result->package_version=6;
    validate_animation_data(*result);

    return result;
}
}
