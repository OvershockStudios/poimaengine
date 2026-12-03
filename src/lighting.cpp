// SPDX-License-Identifier: Apache-2.0
#include "poima/scene.hpp"
#include <algorithm>
#include <cmath>
#include <iterator>
#include <numbers>
#include <stdexcept>

namespace poima {
namespace {
void require(bool ok,const char* message) { if(!ok)throw std::runtime_error(message); }
bool finite_between(float value,float minimum,float maximum) {
    return std::isfinite(value) && value>=minimum && value<=maximum;
}
}
void validate_light(const Light& l) {
    require(l.kind==LightKind::directional || l.kind==LightKind::point || l.kind==LightKind::spot,"Invalid light kind.");
    for(auto x:l.color)require(std::isfinite(x) && x>=0 && x<=1,"Light color must be linear RGB in [0,1].");
    require(std::isfinite(l.intensity) && l.intensity>=0 && l.intensity<=1e9f,"Light intensity must be in [0,1e9].");
    require(std::isfinite(l.range) && l.range>=0 && l.range<=1e9f,"Light range must be in [0,1e9]; zero means unbounded.");
    require(l.kind!=LightKind::directional || l.range==0,"Directional lights cannot have a range.");
    require(std::isfinite(l.inner_angle) && std::isfinite(l.outer_angle) && l.inner_angle>=0 && l.inner_angle<l.outer_angle && l.outer_angle<=90,"Spot half-angles need 0 <= inner < outer <= 90 degrees.");
    const auto& s=l.shadow;
    if(s.angular_size_degrees) {
        require(l.kind==LightKind::directional,"Shadow angular_size_degrees applies only to directional lights.");
        require(std::isfinite(*s.angular_size_degrees) && *s.angular_size_degrees>=0 && *s.angular_size_degrees<=20,"Shadow angular_size_degrees must be in [0,20] degrees.");
    }
    require(std::isfinite(s.near_plane) && s.near_plane>=.001f && s.near_plane<=100,"Shadow near must be in [0.001,100] meters.");
    require(std::isfinite(s.distance) && s.distance>s.near_plane && s.distance<=100000,"Shadow distance must exceed near and be at most 100000 meters.");
    require(std::isfinite(s.bias) && s.bias>=0 && s.bias<=.1f && std::isfinite(s.normal_bias) && s.normal_bias>=0 && s.normal_bias<=1,"Shadow bias must be in [0,0.1]; normal_bias in [0,1] meters.");
    if(s.enabled) {
        require(l.kind!=LightKind::spot || l.outer_angle<=89.5f,"Shadowed spot outer_angle must be at most 89.5 degrees.");
        require(l.kind==LightKind::directional || l.range==0 || l.range>s.near_plane,"Shadowed local light range must exceed shadow near.");
    }
}
std::string_view tone_mapper_name(ToneMapper mapper) noexcept {
    switch (mapper) {
        case ToneMapper::reinhard: return "reinhard";
        case ToneMapper::agx: return "agx";
        case ToneMapper::pbr_neutral: return "pbr_neutral";
        case ToneMapper::aces2_sdr: return "aces2_sdr";
    }
    return {};
}

void validate_environment(const LightingEnvironment& e) {
    require(e.irradiance_volumes.size()<=max_irradiance_volumes,"Too many irradiance volumes.");
    const auto valid=[](float value,float low,float high) {
        return std::isfinite(value) && value>=low && value<=high;
    };
    for(std::size_t index=0;index<e.irradiance_volumes.size();++index) {
        const auto& room=e.irradiance_volumes[index];
        require(valid(room.strength,0,1) && valid(room.fade_m,0,32),"Invalid irradiance strength or fade.");
        for(std::size_t axis=0;axis<3;++axis) {
            const float lo=room.minimum_m[axis],hi=room.maximum_m[axis];
            require(valid(lo,-1e5f,1e5f) && valid(hi,-1e5f,1e5f) && hi-lo>=.01f && room.fade_m<=(hi-lo)*.5f,
                "Irradiance volume bounds need at least 0.01 m extent and space for both fade edges.");
        }
        for(const auto& face:room.irradiance)for(float channel:face)
            require(valid(channel,0,64),"Irradiance coefficients must be finite and in [0,64].");
        if(const auto& solar=room.solar) {
            require(e.sky.enabled && !e.sky.sun.empty(),"Solar irradiance needs an enabled sky linked to a sun.");
            require(solar->id.size()==32 && solar->id.find_first_not_of("0123456789abcdef")==std::string::npos,
                "Solar irradiance requires a 32-digit lowercase hexadecimal ID.");
            require(solar->keys.size()>=2 && solar->keys.size()<=max_solar_irradiance_keys,
                "Solar irradiance requires two to eight keys.");
            std::optional<std::uint32_t> prior;
            for(const auto& key:solar->keys) {
                require(key.minute_of_day<irradiance_minutes_per_day &&
                    (!prior || *prior<key.minute_of_day),"Solar irradiance key minutes must be strictly increasing.");
                prior=key.minute_of_day;
                for(const auto& face:key.irradiance_per_lux)for(float channel:face)
                    require(valid(channel,0,64),"Solar irradiance transfer coefficients must be in [0,64].");
            }
        }
        for(std::size_t previous=0;previous<index;++previous) {
            const auto& other=e.irradiance_volumes[previous];
            require(!room.solar || !other.solar || room.solar->id!=other.solar->id,
                "Solar irradiance room IDs must be unique.");
            bool overlap=true;
            for(std::size_t axis=0;axis<3;++axis)
                overlap&=room.minimum_m[axis]<other.maximum_m[axis] && other.minimum_m[axis]<room.maximum_m[axis];
            require(!overlap,"Irradiance volumes must have disjoint interiors.");
        }
    }
    for(auto x:e.ambient)require(std::isfinite(x) && x>=0 && x<=1e6f,"Ambient fill must be in [0,1e6].");
    require(std::isfinite(e.exposure) && e.exposure>=0 && e.exposure<=1e6f,"Exposure multiplier must be in [0,1e6].");
    require(!e.tone_mapper || !tone_mapper_name(*e.tone_mapper).empty(),"Invalid tone mapper.");
    if(e.auto_exposure) {
        const auto& exposure=*e.auto_exposure;
        require(std::isfinite(exposure.min_stops) && std::isfinite(exposure.max_stops) &&
            exposure.min_stops>=-8 && exposure.min_stops<=exposure.max_stops && exposure.max_stops<=8,
            "Auto exposure stops must be finite and satisfy -8 <= min_stops <= max_stops <= 8.");
        for(const auto speed:{exposure.brighten_stops_per_second,exposure.darken_stops_per_second})
            require(std::isfinite(speed) && speed>=.125f && speed<=32,
                "Auto exposure adaptation speeds must be finite and in [0.125,32] stops per second.");
    }
    const auto& bloom=e.bloom;
    require(std::isfinite(bloom.intensity) && bloom.intensity>=0 && bloom.intensity<=1,
            "Bloom intensity must be finite and in [0,1].");
    require(std::isfinite(bloom.threshold) && bloom.threshold>=0 && bloom.threshold<=65504,
            "Bloom threshold must be finite and in [0,65504].");
    require(std::isfinite(bloom.radius) && bloom.radius>=2 && bloom.radius<=32,
            "Bloom radius must be finite and in [2,32] source pixels.");
    if(e.output_grade) {
        const auto& grade=*e.output_grade;
        require(std::isfinite(grade.input_max) && grade.input_max>=.125f && grade.input_max<=64,
                "Output grade input_max must be finite and in [0.125,64].");
        require(std::isfinite(grade.strength) && grade.strength>=0 && grade.strength<=1,
                "Output grade strength must be finite and in [0,1].");
        require(grade.knots.front()==std::array<float,3>{},"Output grade first knot must be [0,0,0].");
        for(const auto& knot:grade.knots)for(float channel:knot)
            require(std::isfinite(channel) && channel>=0 && channel<=16,
                    "Output grade knot channels must be finite and in [0,16].");
    }
    if(e.screen_reflections) {
        const auto& reflections=*e.screen_reflections;
        require(std::isfinite(reflections.strength) && reflections.strength>=0 && reflections.strength<=1,
                "Screen reflections strength must be finite and in [0,1].");
        require(std::isfinite(reflections.max_distance_m) && reflections.max_distance_m>=.25f && reflections.max_distance_m<=32,
                "Screen reflections max_distance_m must be finite and in [0.25,32].");
        require(std::isfinite(reflections.thickness_m) && reflections.thickness_m>=.01f && reflections.thickness_m<=.5f,
                "Screen reflections thickness_m must be finite and in [0.01,0.5].");
    }
    if(e.screen_contact_shadows) {
        const auto& contact=*e.screen_contact_shadows;
        require(contact.light.size()==32 && contact.light.find_first_not_of("0123456789abcdef")==std::string::npos,
            "Screen contact shadows require a 32-character lowercase hexadecimal light ID.");
        require(finite_between(contact.length_m,.02f,2),"Screen contact shadows length_m must be finite and in [0.02,2].");
        require(finite_between(contact.thickness_m,.001f,.15f) && contact.thickness_m<=contact.length_m,
            "Screen contact shadows thickness_m must be finite, in [0.001,0.15], and at most length_m.");
        require(finite_between(contact.strength,0,1),"Screen contact shadows strength must be finite and in [0,1].");
    }
    if(e.screen_diffuse_bounce) {
        const auto& bounce=*e.screen_diffuse_bounce;
        require(finite_between(bounce.radius_m,.2f,4),"Screen diffuse bounce radius_m must be finite and in [0.2,4].");
        require(finite_between(bounce.thickness_m,.005f,.25f) && bounce.thickness_m<=bounce.radius_m,
            "Screen diffuse bounce thickness_m must be finite, in [0.005,0.25], and at most radius_m.");
        require(finite_between(bounce.strength,0,1),"Screen diffuse bounce strength must be finite and in [0,1].");
        require(!bounce.resolution || *bounce.resolution==DiffuseBounceResolution::full ||
            *bounce.resolution==DiffuseBounceResolution::half,"Screen diffuse bounce resolution must be full or half.");
    }
    if(e.height_fog) {
        const auto& fog=*e.height_fog;
        require(finite_between(fog.density_per_m,0,.75f),"Height fog density_per_m must be finite and in [0,0.75].");
        require(finite_between(fog.base_height_m,-8192,8192),"Height fog base_height_m must be finite and in [-8192,8192].");
        require(finite_between(fog.height_falloff_per_m,0,4),"Height fog height_falloff_per_m must be finite and in [0,4].");
        require(finite_between(fog.start_distance_m,0,300),"Height fog start_distance_m must be finite and in [0,300].");
        require(finite_between(fog.max_distance_m,.1f,512) && fog.max_distance_m>fog.start_distance_m,
            "Height fog max_distance_m must be finite, in [0.1,512], and greater than start_distance_m.");
        for(float channel:fog.ambient_radiance)
            require(finite_between(channel,0,32),"Height fog ambient_radiance must be finite linear RGB in [0,32].");
        require(finite_between(fog.anisotropy,-.8f,.8f),"Height fog anisotropy must be finite and in [-0.8,0.8].");
        require(fog.spot_lights.size()<=2,"Height fog accepts at most two spot lights.");
        for(const auto& spot:fog.spot_lights) {
            require(!spot.entity.empty(),"Height fog spot light needs an entity ID.");
            require(finite_between(spot.scattering,0,1),"Height fog spot light scattering must be finite and in [0,1].");
        }
        require(fog.spot_lights.size()<2 || fog.spot_lights.front().entity!=fog.spot_lights.back().entity,
            "Height fog spot light entities must be distinct.");
    }
    require(e.shadow_filter==ShadowFilter::pcf3_point || e.shadow_filter==ShadowFilter::pcf3_fractional || e.shadow_filter==ShadowFilter::pcss_directional,"Invalid environment shadow filter.");
    require(e.shadow_resolution==256 || e.shadow_resolution==512 || e.shadow_resolution==1024 || e.shadow_resolution==2048,"Shadow resolution must be 256, 512, 1024 or 2048.");
    for(const auto& color:{e.sky.zenith,e.sky.horizon,e.sky.ground})
        for(auto x:color)require(std::isfinite(x) && x>=0 && x<=1,"Sky colors must be finite linear RGB in [0,1].");
    require(std::isfinite(e.sky.horizon_falloff) && e.sky.horizon_falloff>=.1f && e.sky.horizon_falloff<=16,"Sky horizon falloff must be in [0.1,16].");
    require(std::isfinite(e.sky.sun_size_degrees) && e.sky.sun_size_degrees>=.1f && e.sky.sun_size_degrees<=20,"Sky sun angular diameter must be in [0.1,20] degrees.");
    require(std::isfinite(e.sky.sun_intensity) && e.sky.sun_intensity>=0 && e.sky.sun_intensity<=1e6f,"Sky sun intensity must be in [0,1e6].");
    if(e.atmosphere) {
        const auto& profile=*e.atmosphere;
        require(e.sky.enabled && !e.sky.sun.empty(),
            "Atmosphere requires an enabled procedural sky linked to a directional light.");
        if(profile.planet_center_m) {
            require(profile.sea_level_m==0 && !profile.aerial_perspective_m && !profile.clouds,
                "Atmosphere planet_center_m is incompatible with sea_level_m, aerial_perspective_m and clouds.");
            for(double coordinate:*profile.planet_center_m)
                require(std::isfinite(coordinate) && coordinate>=-1e9 && coordinate<=1e9,
                    "Atmosphere planet_center_m coordinates must be finite and in [-1e9,1e9].");
        } else {
            require(std::isfinite(profile.sea_level_m) && profile.sea_level_m>=-1e6 && profile.sea_level_m<=1e6,
                "Atmosphere sea_level_m must be finite and in [-1e6,1e6].");
        }
        require(std::isfinite(profile.aerosol_strength) && profile.aerosol_strength>=0 && profile.aerosol_strength<=4,
            "Atmosphere aerosol_strength must be finite and in [0,4].");
        require(std::isfinite(profile.radiance_scale) && profile.radiance_scale>=0 && profile.radiance_scale<=64,
            "Atmosphere radiance_scale must be finite and in [0,64].");
        if(profile.aerial_perspective_m) {
            const auto distance=*profile.aerial_perspective_m;
            require(finite_between(distance,128,65536),
                "Atmosphere aerial_perspective_m must be finite and in [128,65536].");
        }
        if(profile.clouds) {
            const auto& clouds=*profile.clouds;
            require(finite_between(clouds.base_height_m,250,12000),"Cloud base_height_m must be finite and in [250,12000].");
            require(finite_between(clouds.thickness_m,100,6000),"Cloud thickness_m must be finite and in [100,6000].");
            require(finite_between(clouds.coverage,0,1),"Cloud coverage must be finite and in [0,1].");
            require(finite_between(clouds.extinction_per_km,0,32),"Cloud extinction_per_km must be finite and in [0,32].");
            for(float axis:clouds.wind_m_per_s)
                require(finite_between(axis,-100,100),"Cloud wind_m_per_s must be finite and in [-100,100] on each axis.");
            if(clouds.shadow_strength)
                require(finite_between(*clouds.shadow_strength,0,1),"Cloud shadow_strength must be finite and in [0,1].");
        }
    }
    if(e.ibl) {
        const auto& ibl=*e.ibl;
        require(std::isfinite(ibl.diffuse_intensity) && ibl.diffuse_intensity>=0 && ibl.diffuse_intensity<=64 &&
                std::isfinite(ibl.specular_intensity) && ibl.specular_intensity>=0 && ibl.specular_intensity<=64,
                "IBL diffuse_intensity and specular_intensity must be in [0,64].");
        require(!ibl.enabled || e.sky.enabled,"Enabled IBL requires an enabled procedural sky.");
    }
}
std::size_t shadow_view_count(const Light& l) { return l.enabled && l.shadow.enabled ? (l.kind==LightKind::directional ? 4 : l.kind==LightKind::point ? 6 : 1) : 0; }
void validate_shadow_budget(std::size_t views,std::uint32_t resolution) {
    LightingEnvironment e;e.shadow_resolution=resolution;validate_environment(e);
    require(views<=max_shadow_views,"Scene exceeds the initial 16 shadow-view limit (directional=4, point=6, spot=1).");
    require(views*std::size_t(resolution)*resolution*4<=max_shadow_bytes,"Shadow depth storage exceeds the initial 128 MiB limit.");
}
void append_light(SceneLighting& state,const std::string& id,const Light& light,const Matrix4& world) {
    validate_light(light);state.preview=false;if(!light.enabled)return;
    require(state.lights.size()<max_scene_lights,"A scene exceeds the enabled-light limit.");
    SceneLight result;result.entity_id=id;result.light=light;result.position={world[12],world[13],world[14]};
    for(auto x:result.position)require(std::isfinite(x),"Invalid light world position.");
    if(light.kind!=LightKind::point) {
        const double length=std::hypot(world[8],world[9],world[10]);require(std::isfinite(length) && length>0,"Light world direction is degenerate.");
        result.direction={-world[8]/length,-world[9]/length,-world[10]/length};
    }
    state.lights.push_back(std::move(result));
}
void validate_solar_lighting(const SolarLightingSample& sample) {
    require(sample.world_milliseconds<=max_solar_world_milliseconds,"Solar lighting time is outside the supported game calendar.");
    const auto& direction=sample.toward_sun;
    const auto length=std::hypot(direction[0],direction[1],direction[2]);
    require(std::isfinite(length) && std::abs(length-1)<=1e-6,"Solar lighting needs a finite unit direction toward the sun.");
    require(sample.sun_gain>=0 && sample.sun_gain<=1 && sample.sky_gain>=0 && sample.sky_gain<=1,
        "Solar light and sky gains must be in [0,1].");
    for(const auto value:sample.sun_tint)
        require(value>=0 && value<=1,"Solar light tint must be linear RGB in [0,1].");
    for(const auto value:sample.ambient)
        require(value>=0 && value<=1e6f,"Solar ambient fill must be in [0,1e6].");
}
void resolve_solar_lighting(SceneLighting& state) {
    if(!state.solar_lighting)return;
    const auto& sample=*state.solar_lighting;
    const auto sun=std::ranges::find(state.lights,state.environment.sky.sun,&SceneLight::entity_id);
    require(state.environment.sky.enabled && sun!=state.lights.end() && sun->light.kind==LightKind::directional,
        "Solar lighting requires an enabled procedural sky linked to an enabled directional light.");
    const auto& direction=sample.toward_sun;
    const auto length=std::hypot(direction[0],direction[1],direction[2]);
    for(std::size_t axis=0;axis<3;++axis) {
        sun->direction[axis]=-direction[axis]/length;
        sun->light.color[axis]*=sample.sun_tint[axis];
    }
    sun->light.intensity*=sample.sun_gain;
    constexpr std::uint64_t milliseconds_per_minute=60'000;
    constexpr auto milliseconds_per_day=irradiance_minutes_per_day*milliseconds_per_minute;
    const auto minute=static_cast<double>(sample.world_milliseconds%milliseconds_per_day)/milliseconds_per_minute;
    for(auto& room:state.environment.irradiance_volumes)if(const auto& solar=room.solar) {
        const auto& keys=solar->keys;
        const auto after=std::ranges::upper_bound(keys,minute,{},&SolarIrradianceKey::minute_of_day);
        const auto& left=after==keys.begin() ? keys.back() : *std::prev(after);
        const auto& right=after==keys.end() ? keys.front() : *after;
        const double from=left.minute_of_day-(left.minute_of_day>minute ? irradiance_minutes_per_day : 0.);
        const double to=right.minute_of_day+(right.minute_of_day<=minute ? irradiance_minutes_per_day : 0.);
        const auto t=static_cast<float>((minute-from)/(to-from));
        for(std::size_t face=0;face<room.irradiance.size();++face)for(std::size_t channel=0;channel<3;++channel) {
            const float transfer=std::lerp(left.irradiance_per_lux[face][channel],
                right.irradiance_per_lux[face][channel],t);
            const float incoming=transfer*sun->light.intensity*sun->light.color[channel];
            room.irradiance[face][channel]=std::min(64.f,room.irradiance[face][channel]+incoming);
        }
    }
    state.environment.sky.sun_intensity*=sample.sun_gain;
    state.environment.ambient=sample.ambient;
}
void finalize_lighting(SceneLighting& state) {
    validate_environment(state.environment);
    if(state.preview) {
        state.lights.clear();SceneLight light;light.entity_id="preview";light.light.kind=LightKind::directional;light.light.intensity=std::numbers::pi_v<float>;
        const auto length=std::hypot(.4,.8,.6);light.direction={.4/length,-.8/length,-.6/length};state.lights.push_back(light);state.environment.ambient={.035f,.035f,.035f};
    }
    std::size_t views=0;for(const auto& light:state.lights)views+=shadow_view_count(light.light);
    validate_shadow_budget(views,state.environment.shadow_resolution);
}
}
