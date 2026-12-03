// SPDX-License-Identifier: Apache-2.0
#include "poima/gameplay.hpp"
#include "poima/gameplay_compatibility.hpp"
#include "poima/native_gameplay_artifact.hpp"
#include <nlohmann/json.hpp>
#include <array>
#include <cstring>
#include <iostream>
#include <stdexcept>
using namespace poima;
namespace {
void check(bool condition,const char* message) {if(!condition)throw std::runtime_error(message);}
template<class F>void rejects(F action) {bool rejected=false;try {action();}catch(const std::exception&) {rejected=true;}check(rejected,"Incompatible ABI unexpectedly accepted.");}
struct Extended {PoimaGameServices services{};std::array<unsigned char,64> opaque;};
static_assert(offsetof(Extended,opaque)==176);
struct Host {unsigned reads=0,events=0,requests=0;};
Extended host(Host& state) {
    Extended value;value.opaque.fill(0xa5);auto& s=value.services;s.version=7;s.bytes=sizeof(value);s.context=&state;
    auto unused=[](auto...)->int32_t {return -1;};
    s.entity=unused;s.raycast=unused;s.move=unused;s.sound=unused;s.animation_get=unused;s.animation_set=unused;
    s.save_info=unused;s.save_request=unused;s.save_result=unused;s.component_query=unused;s.component_get=unused;s.component_set=unused;
    s.entity_alive=unused;s.spawn=unused;s.despawn=unused;s.template_component_get=unused;s.ui_edit=unused;
    s.ui_get=[](void* context,const PoimaUiId* id,PoimaGameUiState* output,char* text,uint32_t capacity,uint32_t* written,PoimaGameError*)->int32_t {
        if(id->high || id->low!=2 || capacity<8)return -1;
        ++static_cast<Host*>(context)->reads;*output={};output->kind=1;output->visible=output->enabled=output->effective_visible=output->effective_enabled=1;
        output->text_bytes=*written=8;std::memcpy(text,"Original",8);return 0;
    };
    s.control_info=[](void* context,PoimaGameUiControlEvent* output,PoimaGameError*)->int32_t {
        ++static_cast<Host*>(context)->events;*output={};output->element.low=3;output->sequence=42;output->action_bytes=5;std::memcpy(output->action,"pause",5);return 0;
    };
    s.control_request=[](void* context,uint32_t intent,PoimaGameError*)->int32_t {if(intent!=2)return -1;++static_cast<Host*>(context)->requests;return 0;};
    return value;
}
void policy() {
    using namespace gameplay_abi;
    const Contract baseline;
    check(compatibility_error(baseline,baseline).empty(),"Baseline compatibility rejected.");
    auto extended=baseline;extended.services_bytes=240;
    check(compatibility_error(baseline,extended).empty(),"Appended host prefix rejected.");
    check(!compatibility_error(extended,baseline).empty(),"Missing required tail accepted.");
    for(bool requirement:{false,true}) {
        auto invalid=[&](Contract changed) {check(!(requirement?compatibility_error(changed,baseline):compatibility_error(baseline,changed)).empty(),"Invalid contract accepted.");};
        auto changed=baseline;changed.call_version=2;invalid(changed);
        changed=baseline;changed.call_bytes=88;invalid(changed);
        changed=baseline;changed.services_version=8;invalid(changed);
        changed=baseline;changed.services_bytes=175;invalid(changed);
        changed=baseline;changed.features.clear();invalid(changed);
    }
    auto changed=baseline;changed.features.push_back("unimplemented_tail");check(!compatibility_error(changed,extended).empty(),"Unknown required feature accepted.");
    changed=baseline;changed.features.push_back(baseline_feature);check(!compatibility_error(changed,baseline).empty(),"Duplicate feature accepted.");
    auto collections=baseline;collections.features.push_back(collections_feature);
    check(!compatibility_error(collections,baseline).empty(),"Collection game accepted by scalar-only runtime.");
    check(compatibility_error(collections,available_contract()).empty(),"Collection game rejected by capable runtime.");
    check(compatibility_error(baseline,available_contract()).empty(),"Collection capability broke old scalar game.");
    check(collections.services_version==7 && collections.services_bytes==176,"Collection feature changed baseline ABI.");
    const auto capable=available_contract(true,false);
    auto previous_wetness_host=capable;
    previous_wetness_host.services_bytes=surface_wetness_services_bytes;
    std::erase(previous_wetness_host.features,std::string(solar_lighting_feature));
    std::erase(previous_wetness_host.features,std::string(weather_wind_feature));
    std::erase(previous_wetness_host.features,std::string(water_sample_feature));
    // Explicit pre-physical host fixture, not a downgraded current response.
    Contract legacy400;legacy400.services_bytes=400;
    legacy400.features={baseline_feature,persistence_feature,collections_feature,animation_feature,animation_layers_feature,
        character_input_feature,instances_feature,player_preferences_feature,input_actions_feature,hit_regions_feature,
        two_bone_ik_feature,root_motion_feature,camera_lens_feature,character_stance_feature,two_bone_ik_orientation_feature,
        grounding_control_feature,animation_rate_feature,camera_pose_feature,capsule_cast_feature};
    if(poima::runtime_navigation_available())legacy400.features.push_back(navigation_feature);
    check(compatibility_error(baseline,legacy400).empty(),"Explicit old400 host fixture is invalid.");
    auto clearance=baseline;
    clearance.services_bytes=capsule_cast_services_bytes;
    clearance.features.insert(clearance.features.end(),{two_bone_ik_feature,capsule_cast_feature,ik_clearance_feature});
    check(compatibility_error(clearance,capable).empty() &&
        !compatibility_error(clearance,legacy400).empty(),"IK clearance requires its named capability.");
    auto clearance_without_capsule=clearance;
    std::erase(clearance_without_capsule.features,std::string(capsule_cast_feature));
    check(!compatibility_error(clearance_without_capsule,capable).empty() &&
        !compatibility_error(baseline,clearance_without_capsule).empty(),"IK clearance requires the capsule query capability.");

    auto attachment=baseline;attachment.services_bytes=528;attachment.features.push_back(item_attachment_feature);
    check(compatibility_error(attachment,capable).empty(),"Attachment unexpectedly requires another optional service.");
    auto old_attachment_host=previous_wetness_host;old_attachment_host.services_bytes=512;
    std::erase(old_attachment_host.features,std::string(particle_burst_feature));
    std::erase(old_attachment_host.features,std::string(surface_mark_feature));
    std::erase(old_attachment_host.features,std::string(surface_mark_direction_feature));
    std::erase(old_attachment_host.features,std::string(surface_mark_texture_feature));
    std::erase(old_attachment_host.features,std::string(surface_mark_timed_feature));
    std::erase(old_attachment_host.features,std::string(surface_wetness_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_contact_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_surface_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_recovery_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_release_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_pickup_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_orientation_feature));
    std::erase(old_attachment_host.features,std::string(item_attachment_aim_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_clearance_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_pose_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_blend_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_steering_feature));
    std::erase(old_attachment_host.features,std::string(item_pickup_hand_fallback_feature));
    check(!compatibility_error(attachment,old_attachment_host).empty(),"Old host accepted attachment requirements.");
    auto burst=baseline;burst.services_bytes=particle_services_bytes;burst.features.push_back(particle_burst_feature);
    check(compatibility_error(burst,capable).empty() && compatibility_error(burst,burst).empty(),
        "Particle bursts require no unrelated feature.");
    auto attachment_and_burst=burst;attachment_and_burst.features.push_back(item_attachment_feature);
    check(compatibility_error(attachment_and_burst,capable).empty(),"Attachment and particle rights cannot coexist.");
    auto missing_burst=capable;std::erase(missing_burst.features,std::string(particle_burst_feature));
    check(!compatibility_error(burst,missing_burst).empty(),"Opaque allocation granted particle bursts.");
    missing_burst.services_bytes=item_attachment_services_bytes;
    std::erase(missing_burst.features,std::string(solar_lighting_feature));
    std::erase(missing_burst.features,std::string(weather_wind_feature));
    std::erase(missing_burst.features,std::string(water_sample_feature));
    std::erase(missing_burst.features,std::string(surface_mark_feature));
    std::erase(missing_burst.features,std::string(surface_mark_direction_feature));
    std::erase(missing_burst.features,std::string(surface_mark_texture_feature));
    std::erase(missing_burst.features,std::string(surface_mark_timed_feature));
    std::erase(missing_burst.features,std::string(surface_wetness_feature));
    check(compatibility_error(attachment,missing_burst).empty() && !compatibility_error(burst,missing_burst).empty(),
        "Previous attachment runtime compatibility changed.");
    auto short_burst=burst;short_burst.services_bytes=item_attachment_services_bytes;
    check(!compatibility_error(short_burst,capable).empty() && !compatibility_error(baseline,short_burst).empty(),
        "Short allocation was accepted for particle bursts.");
    auto mark=baseline;mark.services_bytes=surface_mark_services_bytes;mark.features.push_back(surface_mark_feature);
    check(compatibility_error(mark,capable).empty() && compatibility_error(mark,mark).empty(),
        "Surface marks require no unrelated feature.");
    auto all_effects=mark;all_effects.features.insert(all_effects.features.end(),{particle_burst_feature,item_attachment_feature});
    check(compatibility_error(all_effects,capable).empty(),"Surface marks, particles and attachments could not coexist.");
    auto missing_mark=capable;std::erase(missing_mark.features,std::string(surface_mark_feature));
    check(!compatibility_error(mark,missing_mark).empty(),"Opaque allocation granted surface marks.");
    missing_mark.services_bytes=particle_services_bytes;
    std::erase(missing_mark.features,std::string(solar_lighting_feature));
    std::erase(missing_mark.features,std::string(weather_wind_feature));
    std::erase(missing_mark.features,std::string(water_sample_feature));
    std::erase(missing_mark.features,std::string(surface_mark_direction_feature));
    std::erase(missing_mark.features,std::string(surface_mark_texture_feature));
    std::erase(missing_mark.features,std::string(surface_mark_timed_feature));
    std::erase(missing_mark.features,std::string(surface_wetness_feature));
    check(compatibility_error(burst,missing_mark).empty() && !compatibility_error(mark,missing_mark).empty(),
        "Previous particle host compatibility changed.");
    auto short_mark=mark;short_mark.services_bytes=particle_services_bytes;
    check(!compatibility_error(short_mark,capable).empty() && !compatibility_error(baseline,short_mark).empty(),
        "Short allocation was accepted for surface marks.");
    auto directional=baseline;
    directional.services_bytes=surface_mark_direction_services_bytes;
    directional.features.push_back(surface_mark_direction_feature);
    check(compatibility_error(directional,capable).empty() && compatibility_error(directional,directional).empty(),
        "Directional placement requires an unrelated optional service.");
    auto previous_mark_host=previous_wetness_host;
    previous_mark_host.services_bytes=surface_mark_services_bytes;
    std::erase(previous_mark_host.features,std::string(surface_mark_direction_feature));
    std::erase(previous_mark_host.features,std::string(surface_mark_texture_feature));
    std::erase(previous_mark_host.features,std::string(surface_mark_timed_feature));
    std::erase(previous_mark_host.features,std::string(surface_wetness_feature));
    check(compatibility_error(mark,previous_mark_host).empty() && !compatibility_error(directional,previous_mark_host).empty(),
        "The 544-byte host lost V1 support or granted directional placement.");
    auto opaque_direction_host=previous_mark_host;
    opaque_direction_host.services_bytes=surface_mark_direction_services_bytes;
    check(!compatibility_error(directional,opaque_direction_host).empty(),"Opaque allocation granted directional placement.");
    auto short_direction=directional;
    short_direction.services_bytes=surface_mark_services_bytes;
    check(!compatibility_error(short_direction,capable).empty() && !compatibility_error(baseline,short_direction).empty(),
        "Short allocation was accepted for directional placement.");
    auto unnamed_direction=mark;
    unnamed_direction.services_bytes=surface_mark_direction_services_bytes;
    check(!compatibility_error(unnamed_direction,capable).empty(),"Unnamed directional requirement was accepted.");
    auto mixed_direction=all_effects;
    mixed_direction.services_bytes=surface_mark_direction_services_bytes;
    mixed_direction.features.push_back(surface_mark_direction_feature);
    check(compatibility_error(mixed_direction,capable).empty(),"Directional and legacy marks cannot coexist with earlier effects.");
    auto textured=baseline;
    textured.services_bytes=surface_mark_texture_services_bytes;
    textured.features.push_back(surface_mark_texture_feature);
    check(compatibility_error(textured,capable).empty() && compatibility_error(textured,textured).empty(),
        "Textured placement requires an unrelated optional service.");
    auto previous_direction_host=previous_wetness_host;
    previous_direction_host.services_bytes=surface_mark_direction_services_bytes;
    std::erase(previous_direction_host.features,std::string(surface_mark_texture_feature));
    std::erase(previous_direction_host.features,std::string(surface_mark_timed_feature));
    std::erase(previous_direction_host.features,std::string(surface_wetness_feature));
    check(compatibility_error(mixed_direction,previous_direction_host).empty() &&
        !compatibility_error(textured,previous_direction_host).empty(),"The 552-byte host lost directional support or granted textured placement.");
    auto opaque_texture_host=previous_direction_host;
    opaque_texture_host.services_bytes=surface_mark_texture_services_bytes;
    check(!compatibility_error(textured,opaque_texture_host).empty(),"Opaque allocation granted textured placement.");
    auto short_texture_host=previous_wetness_host;
    short_texture_host.services_bytes=559;
    std::erase(short_texture_host.features,std::string(surface_wetness_feature));
    check(!compatibility_error(baseline,short_texture_host).empty(),"Short allocation advertised textured placement.");
    auto unnamed_texture=mixed_direction;
    unnamed_texture.services_bytes=surface_mark_texture_services_bytes;
    check(!compatibility_error(unnamed_texture,capable).empty(),"Unnamed textured requirement was accepted.");
    constexpr auto effect_features=std::array{item_attachment_feature,particle_burst_feature,surface_mark_feature,surface_mark_direction_feature};
    for(unsigned mask=0;mask<16;++mask) {
        auto combined=textured;
        for(std::size_t index=0;index<effect_features.size();++index)
            if(mask&(1u<<index))combined.features.push_back(effect_features[index]);
        check(compatibility_error(combined,capable).empty(),"Textured placement displaced another named extension.");
        for(const auto wrong_extent:{544u,552u,559u,561u}) {
            combined.services_bytes=wrong_extent;
            check(!compatibility_error(combined,capable).empty(),"Textured placement accepted a noncanonical prefix.");
        }
    }
    auto timed=baseline;
    timed.services_bytes=surface_mark_timed_services_bytes;
    timed.features.push_back(surface_mark_timed_feature);
    check(compatibility_error(timed,capable).empty() && compatibility_error(timed,timed).empty(),
        "Timed placement requires an unrelated optional service.");
    auto previous_texture_host=previous_wetness_host;
    previous_texture_host.services_bytes=surface_mark_texture_services_bytes;
    std::erase(previous_texture_host.features,std::string(surface_mark_timed_feature));
    std::erase(previous_texture_host.features,std::string(surface_wetness_feature));
    check(compatibility_error(textured,previous_texture_host).empty() &&
        !compatibility_error(timed,previous_texture_host).empty(),"The 560-byte host lost textured support or granted timed placement.");
    auto opaque_timed_host=previous_texture_host;
    opaque_timed_host.services_bytes=surface_mark_timed_services_bytes;
    check(!compatibility_error(timed,opaque_timed_host).empty(),"Opaque allocation granted timed placement.");
    auto short_timed_host=previous_wetness_host;
    short_timed_host.services_bytes=surface_mark_timed_services_bytes-1;
    std::erase(short_timed_host.features,std::string(surface_wetness_feature));
    check(!compatibility_error(baseline,short_timed_host).empty(),"Short allocation advertised timed placement.");
    auto unnamed_timed=textured;
    unnamed_timed.services_bytes=surface_mark_timed_services_bytes;
    check(!compatibility_error(unnamed_timed,capable).empty(),"Unnamed timed requirement was accepted.");
    constexpr auto timed_peer_features=std::array{item_attachment_feature,particle_burst_feature,
        surface_mark_feature,surface_mark_direction_feature,surface_mark_texture_feature};
    for(unsigned mask=0;mask<32;++mask) {
        auto combined=timed;
        for(std::size_t index=0;index<timed_peer_features.size();++index)
            if(mask&(1u<<index))combined.features.push_back(timed_peer_features[index]);
        check(compatibility_error(combined,capable).empty(),"Timed placement displaced another named extension.");
        for(const auto wrong_extent:{544u,552u,560u,567u,569u}) {
            combined.services_bytes=wrong_extent;
            check(!compatibility_error(combined,capable).empty(),"Timed placement accepted a noncanonical prefix.");
        }
    }
    auto wetness=baseline;
    wetness.services_bytes=surface_wetness_services_bytes;
    wetness.features.push_back(surface_wetness_feature);
    check(compatibility_error(wetness,capable).empty() && compatibility_error(wetness,wetness).empty(),
        "Wetness requires an unrelated optional service.");
    auto previous_timed_host=previous_wetness_host;
    previous_timed_host.services_bytes=surface_mark_timed_services_bytes;
    std::erase(previous_timed_host.features,std::string(surface_wetness_feature));
    check(compatibility_error(timed,previous_timed_host).empty() && !compatibility_error(wetness,previous_timed_host).empty(),
        "The 568-byte host lost timed-mark support or granted surface wetness.");
    auto opaque_wetness_host=previous_timed_host;
    opaque_wetness_host.services_bytes=surface_wetness_services_bytes;
    check(!compatibility_error(wetness,opaque_wetness_host).empty(),"Opaque allocation granted surface wetness.");
    for(const auto wrong_extent:{568u,575u,577u}) {
        auto invalid=wetness;invalid.services_bytes=wrong_extent;
        check(!compatibility_error(invalid,capable).empty(),"Wetness accepted a noncanonical required prefix.");
    }
    auto short_wetness_host=previous_wetness_host;
    short_wetness_host.services_bytes=surface_wetness_services_bytes-1;
    check(!compatibility_error(baseline,short_wetness_host).empty(),"A short allocation advertised surface wetness.");
    for(const auto feature:{surface_mark_timed_feature,surface_mark_texture_feature,surface_mark_direction_feature,
        surface_mark_feature,particle_burst_feature,item_attachment_feature})wetness.features.push_back(feature);
    check(compatibility_error(wetness,capable).empty(),"Wetness and previously named mark, particle or attachment operations cannot coexist.");
    auto solar=baseline;
    solar.services_bytes=solar_lighting_services_bytes;
    solar.features.push_back(solar_lighting_feature);
    check(compatibility_error(solar,solar).empty() && compatibility_error(solar,capable).empty(),
        "Solar lighting requires an unrelated optional service.");
    check(compatibility_error(wetness,previous_wetness_host).empty() && !compatibility_error(solar,previous_wetness_host).empty(),
        "The 576-byte host lost wetness support or granted solar lighting.");
    auto opaque_solar_host=previous_wetness_host;
    opaque_solar_host.services_bytes=solar_lighting_services_bytes;
    check(compatibility_error(baseline,opaque_solar_host).empty() && !compatibility_error(solar,opaque_solar_host).empty(),
        "Opaque allocation granted solar lighting.");
    auto short_solar_host=capable;
    short_solar_host.services_bytes=solar_lighting_services_bytes-1;
    check(!compatibility_error(baseline,short_solar_host).empty(),"Short host allocation advertised solar lighting.");
    solar.features.insert(solar.features.end(),wetness.features.begin()+1,wetness.features.end());
    check(compatibility_error(solar,capable).empty(),"Solar lighting displaced wetness or earlier named extensions.");
    auto contact=attachment;contact.features.push_back(item_attachment_contact_feature);
    check(compatibility_error(contact,capable).empty(),"Contact requires no longer service table.");
    auto before_pickup=capable;std::erase(before_pickup.features,std::string(item_attachment_pickup_feature));
    std::erase(before_pickup.features,std::string(item_pickup_orientation_feature));
    std::erase(before_pickup.features,std::string(item_pickup_clearance_feature));
    std::erase(before_pickup.features,std::string(item_pickup_pose_feature));
    std::erase(before_pickup.features,std::string(item_pickup_blend_feature));
    std::erase(before_pickup.features,std::string(item_pickup_steering_feature));
    std::erase(before_pickup.features,std::string(item_pickup_hand_fallback_feature));
    auto before_release=before_pickup;std::erase(before_release.features,std::string(item_attachment_release_feature));
    auto release=attachment;release.features.push_back(item_attachment_release_feature);
    check(compatibility_error(release,capable).empty() && compatibility_error(attachment,before_release).empty() &&
        !compatibility_error(release,before_release).empty(),"Item release needs its named capability at the same extent.");
    auto release_without_attachment=release;std::erase(release_without_attachment.features,std::string(item_attachment_feature));
    check(!compatibility_error(release_without_attachment,capable).empty() &&
        !compatibility_error(baseline,release_without_attachment).empty(),"Item release needs the base attachment feature.");
    auto original_surface=before_release;std::erase(original_surface.features,std::string(item_attachment_recovery_feature));
    auto original_contact=original_surface;std::erase(original_contact.features,std::string(item_attachment_surface_feature));
    auto surface=contact;surface.features.push_back(item_attachment_surface_feature);
    check(compatibility_error(surface,capable).empty() && compatibility_error(contact,original_contact).empty() &&
        !compatibility_error(surface,original_contact).empty(),"Surface probes must negotiate their own command feature.");
    auto surface_without_contact=surface;std::erase(surface_without_contact.features,std::string(item_attachment_contact_feature));
    check(!compatibility_error(surface_without_contact,capable).empty() &&
        !compatibility_error(baseline,surface_without_contact).empty(),"Surface probes need the contact dependency.");
    auto recovery=surface;recovery.features.push_back(item_attachment_recovery_feature);
    check(compatibility_error(recovery,capable).empty() && compatibility_error(surface,original_surface).empty() &&
        !compatibility_error(recovery,original_surface).empty(),"Recoverable transfers must negotiate version 4.");
    auto pickup=recovery;pickup.features.push_back(item_attachment_pickup_feature);
    check(compatibility_error(pickup,capable).empty() && compatibility_error(recovery,before_pickup).empty() &&
        !compatibility_error(pickup,before_pickup).empty(),"Pickup must negotiate version 6 at the same extent.");
    auto final_pickup=pickup;final_pickup.features.push_back(item_pickup_clearance_feature);
    auto before_hand=capable;std::erase(before_hand.features,std::string(item_pickup_hand_fallback_feature));
    auto before_steering=before_hand;std::erase(before_steering.features,std::string(item_pickup_steering_feature));
    auto before_blend=before_steering;std::erase(before_blend.features,std::string(item_pickup_blend_feature));
    auto before_pose=before_blend;std::erase(before_pose.features,std::string(item_pickup_pose_feature));
    auto before_final=before_pose;std::erase(before_final.features,std::string(item_pickup_clearance_feature));
    check(compatibility_error(final_pickup,capable).empty() && compatibility_error(pickup,before_final).empty() &&
        !compatibility_error(final_pickup,before_final).empty(),"Final pickup clearance requires its own feature at the same extent.");
    auto pickup_pose=final_pickup;pickup_pose.features.push_back(item_pickup_pose_feature);
    check(compatibility_error(pickup_pose,capable).empty() && compatibility_error(final_pickup,before_pose).empty() &&
        !compatibility_error(pickup_pose,before_pose).empty(),"Pickup pose fallback requires its own feature at the same extent.");
    auto pose_without_clearance=pickup_pose;std::erase(pose_without_clearance.features,std::string(item_pickup_clearance_feature));
    check(!compatibility_error(pose_without_clearance,capable).empty() &&
        !compatibility_error(baseline,pose_without_clearance).empty(),"Pickup pose fallback requires final clearance.");
    auto pickup_blend_requirements=pickup_pose;pickup_blend_requirements.features.push_back(item_pickup_blend_feature);
    check(compatibility_error(pickup_blend_requirements,capable).empty() &&
        compatibility_error(pickup_pose,before_blend).empty() &&
        !compatibility_error(pickup_blend_requirements,before_blend).empty(),
        "Blended pickup fallback must negotiate its named feature at the same extent.");
    auto blend_without_pose=pickup_blend_requirements;
    std::erase(blend_without_pose.features,std::string(item_pickup_pose_feature));
    check(!compatibility_error(blend_without_pose,capable).empty() &&
        !compatibility_error(baseline,blend_without_pose).empty(),"Blended pickup fallback requires pose support.");
    auto pickup_steering=pickup_blend_requirements;pickup_steering.features.push_back(item_pickup_steering_feature);
    check(compatibility_error(pickup_steering,capable).empty() &&
        compatibility_error(pickup_blend_requirements,before_steering).empty() &&
        !compatibility_error(pickup_steering,before_steering).empty(),
        "Pickup steering requires its named feature at the same extent.");
    auto steering_without_blend=pickup_steering;
    std::erase(steering_without_blend.features,std::string(item_pickup_blend_feature));
    check(!compatibility_error(steering_without_blend,capable).empty() &&
        !compatibility_error(baseline,steering_without_blend).empty(),"Pickup steering requires blended fallback.");
    auto pickup_hand=pickup_steering;pickup_hand.features.push_back(item_pickup_hand_fallback_feature);
    check(compatibility_error(pickup_hand,capable).empty() && compatibility_error(pickup_steering,before_hand).empty() &&
        !compatibility_error(pickup_hand,before_hand).empty(),"Pickup hand fallback requires its named feature at the same extent.");
    auto hand_without_steering=pickup_hand;std::erase(hand_without_steering.features,std::string(item_pickup_steering_feature));
    check(!compatibility_error(hand_without_steering,capable).empty() &&
        !compatibility_error(baseline,hand_without_steering).empty(),"Pickup hand fallback requires steering.");
    std::erase(final_pickup.features,std::string(item_attachment_pickup_feature));
    check(!compatibility_error(final_pickup,capable).empty() &&
        !compatibility_error(baseline,final_pickup).empty(),"Final pickup clearance requires sampled pickup support.");
    auto orientation=pickup;orientation.features.push_back(item_pickup_orientation_feature);
    auto before_orientation=capable;std::erase(before_orientation.features,std::string(item_pickup_orientation_feature));
    check(compatibility_error(orientation,capable).empty() && compatibility_error(pickup,before_orientation).empty() &&
        !compatibility_error(orientation,before_orientation).empty(),"Oriented pickup requires its named feature at the same extent.");
    auto orientation_without_pickup=orientation;
    std::erase(orientation_without_pickup.features,std::string(item_attachment_pickup_feature));
    check(!compatibility_error(orientation_without_pickup,capable).empty() &&
        !compatibility_error(baseline,orientation_without_pickup).empty(),"Oriented pickup requires pickup.");
    auto pickup_without_recovery=pickup;std::erase(pickup_without_recovery.features,std::string(item_attachment_recovery_feature));
    check(!compatibility_error(pickup_without_recovery,capable).empty() &&
        !compatibility_error(baseline,pickup_without_recovery).empty(),"Pickup requires recovery.");
    auto aim=attachment;aim.features.push_back(item_attachment_aim_feature);
    auto before_aim=capable;std::erase(before_aim.features,std::string(item_attachment_aim_feature));
    check(compatibility_error(aim,capable).empty() && compatibility_error(pickup,before_aim).empty() &&
        !compatibility_error(aim,before_aim).empty(),"Released-item aim needs its named capability at the same extent.");
    auto aim_without_attachment=aim;std::erase(aim_without_attachment.features,std::string(item_attachment_feature));
    check(!compatibility_error(aim_without_attachment,capable).empty() &&
        !compatibility_error(baseline,aim_without_attachment).empty(),"Released-item aim needs the base attachment feature.");
    auto recovery_without_surface=recovery;std::erase(recovery_without_surface.features,std::string(item_attachment_surface_feature));
    check(!compatibility_error(recovery_without_surface,capable).empty() &&
        !compatibility_error(baseline,recovery_without_surface).empty(),"Grip recovery needs the surface feature.");
    auto original_attachment=original_contact;std::erase(original_attachment.features,std::string(item_attachment_contact_feature));
    check(compatibility_error(attachment,original_attachment).empty() && !compatibility_error(contact,original_attachment).empty(),
        "Old attachment host advertised a version-2 command it cannot accept.");
    auto contact_without_dependency=contact;std::erase(contact_without_dependency.features,std::string(item_attachment_feature));
    check(!compatibility_error(contact_without_dependency,capable).empty() &&
        !compatibility_error(baseline,contact_without_dependency).empty(),"Guard admitted without the base attachment capability.");
    auto wrong_attachment=attachment;wrong_attachment.services_bytes=512;
    check(!compatibility_error(wrong_attachment,capable).empty() && !compatibility_error(baseline,wrong_attachment).empty(),
        "Attachment prefix was accepted without both its name and extent.");
    check(physical_rig_drive_services_bytes==448u,"Frozen physical drive extent changed.");
    check(physical_rig_animation_services_bytes==496u,"Frozen physical animation extent changed.");
    check(surface_mark_services_bytes==544u,"Frozen surface mark extent changed.");
    check(surface_mark_direction_services_bytes==552u,"Frozen directional mark extent changed.");
    check(surface_mark_texture_services_bytes==560u,"Frozen textured mark extent changed.");
    check(surface_mark_timed_services_bytes==568u,"Frozen timed mark extent changed.");
    check(surface_wetness_services_bytes==576u,"Frozen surface wetness extent changed.");
    check(capable.services_version==7 && capable.services_bytes==water_sample_services_bytes && capable.services_bytes==616u &&
        std::find(capable.features.begin(),capable.features.end(),solar_lighting_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),surface_wetness_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),surface_mark_timed_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),surface_mark_texture_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),surface_mark_direction_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),surface_mark_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),item_attachment_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),physical_recovery_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),physical_rig_drive_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),physical_rig_animation_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),animation_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),"animation_layers_v1")!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),player_preferences_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),input_actions_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),hit_regions_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),two_bone_ik_feature)!=capable.features.end() &&
        std::find(capable.features.begin(),capable.features.end(),physical_rig_feature)!=capable.features.end(),"Runtime did not declare its actual named service extent.");
    const auto exchange_capable=available_contract();
    check(exchange_capable.services_bytes==water_sample_services_bytes && exchange_capable.services_bytes==616u,
        "Storage-enabled host did not declare its current ABI extent.");
    auto wind=baseline;wind.services_bytes=weather_wind_services_bytes;
    wind.features.push_back(weather_wind_feature);
    check(compatibility_error(wind,available_contract(true,false)).empty(),
        "Weather wind should be available without a storage network.");
    auto sample=baseline;sample.services_bytes=water_sample_services_bytes;
    sample.features.push_back(water_sample_feature);
    check(compatibility_error(sample,available_contract(false,false)).empty(),
        "Water point reads must remain available without a water binding.");
    auto former_host=exchange_capable;
    std::erase(former_host.features,std::string(water_sample_feature));
    former_host.services_bytes=weather_wind_services_bytes;
    check(compatibility_error(wind,former_host).empty() && !compatibility_error(sample,former_host).empty(),
        "A legacy 608-byte host must grant wind and refuse the new extension.");
    auto unnamed=exchange_capable;
    std::erase(unnamed.features,std::string(water_sample_feature));
    check(!compatibility_error(sample,unnamed).empty(),"A large extent granted water sampling without its name.");
    auto short_sample=exchange_capable;short_sample.services_bytes=weather_wind_services_bytes;
    check(!compatibility_error(baseline,short_sample).empty(),"Host declared water sampling beyond its actual extent.");
    auto short_wind=former_host;short_wind.services_bytes=reservoir_exchange_services_bytes;
    std::erase(former_host.features,std::string(weather_wind_feature));
    former_host.services_bytes=reservoir_exchange_services_bytes;
    check(!compatibility_error(wind,former_host).empty(),"A legacy 600-byte host granted weather wind.");
    check(!compatibility_error(baseline,short_wind).empty(),"Host advertised the weather wind tail without its extent.");
    auto exchange=baseline;exchange.services_bytes=reservoir_exchange_services_bytes;
    exchange.features.push_back(reservoir_exchange_feature);
    check(compatibility_error(exchange,exchange_capable).empty(),"Named reservoir exchange requirement rejected.");
    check(compatibility_error(exchange,former_host).empty(),"New declarations invalidated the legacy reservoir host.");
    check(!compatibility_error(exchange,available_contract(true,false)).empty(),"A world with no storage grants reservoir exchange.");
    auto opaque_exchange=exchange_capable;std::erase(opaque_exchange.features,std::string(reservoir_exchange_feature));
    check(!compatibility_error(exchange,opaque_exchange).empty(),"Opaque extent grants reservoir exchange.");
    auto short_exchange=exchange_capable;short_exchange.services_bytes=solar_lighting_services_bytes;
    check(!compatibility_error(baseline,short_exchange).empty(),"Host declares reservoir exchange beyond its actual extent.");
    auto animation=baseline;animation.services_bytes=192;animation.features.push_back(animation_feature);
    check(compatibility_error(animation,capable).empty(),"Negotiated animation extension rejected.");
    check(!compatibility_error(animation,baseline).empty(),"Animation extension accepted by baseline host.");
    auto missing_feature=capable;missing_feature.features.erase(std::remove(missing_feature.features.begin(),missing_feature.features.end(),animation_feature),missing_feature.features.end());
    check(!compatibility_error(animation,missing_feature).empty(),"A large service extent granted an undeclared animation feature.");
    auto short_animation=animation;short_animation.services_bytes=176;
    check(!compatibility_error(short_animation,capable).empty(),"Animation requirement omitted its required tail extent.");
    auto short_host=capable;short_host.services_bytes=176;
    check(!compatibility_error(baseline,short_host).empty(),"Runtime declared animation capability without allocating its tail.");
    auto duplicate_animation=animation;duplicate_animation.features.push_back(animation_feature);
    check(!compatibility_error(duplicate_animation,capable).empty(),"Duplicate animation requirement accepted.");
    auto layers=animation;layers.services_bytes=208;layers.features.push_back("animation_layers_v1");
    check(compatibility_error(layers,capable).empty(),"Named layered requirement rejected.");
    check(!compatibility_error(layers,animation).empty(),"Layered game accepted by inertial-only host.");
    for(unsigned bytes:{176u,192u,200u,207u,209u,240u}) {
        auto bad=layers;bad.services_bytes=bytes;
        check(!compatibility_error(bad,capable).empty(),"Layered requirement accepted wrong prefix extent.");
    }
    auto without_inertia=layers;without_inertia.features.erase(std::remove(without_inertia.features.begin(),without_inertia.features.end(),animation_feature),without_inertia.features.end());
    check(!compatibility_error(without_inertia,capable).empty(),"Layers granted without their inertial dependency.");
    auto without_layers=capable;without_layers.features.erase(std::remove(without_layers.features.begin(),without_layers.features.end(),"animation_layers_v1"),without_layers.features.end());
    check(!compatibility_error(layers,without_layers).empty(),"Opaque large extent granted an unnamed layer feature.");
    auto appended=legacy400;appended.services_bytes=400;appended.features.push_back("future_available_v1");
    check(compatibility_error(layers,appended).empty(),"Larger same-epoch host rejected a known layered prefix.");
    check(std::find(capable.features.begin(),capable.features.end(),character_input_feature)!=capable.features.end(),"Runtime omitted independent character input capability.");
    for(unsigned animation_kind:{0u,1u,2u}) {
        auto actor=baseline;actor.services_bytes=216;actor.features.push_back(character_input_feature);
        if(animation_kind)actor.features.push_back(animation_feature);
        if(animation_kind==2)actor.features.push_back(animation_layers_feature);
        check(compatibility_error(actor,capable).empty(),"Valid character/animation feature combination rejected.");
        auto character_only=baseline;character_only.services_bytes=216;character_only.features.push_back(character_input_feature);
        check(compatibility_error(actor,character_only).empty()==(animation_kind==0),"Character allocation granted undeclared animation features.");
        for(unsigned size:{176u,192u,208u,215u,217u,240u}) {
            auto wrong=actor;wrong.services_bytes=size;
            check(!compatibility_error(wrong,capable).empty(),"Character requirement accepted wrong prefix extent.");
        }
        auto no_character=capable;std::erase(no_character.features,std::string(character_input_feature));
        check(!compatibility_error(actor,no_character).empty(),"Opaque extent granted unnamed character input.");
        auto old_host=capable;old_host.services_bytes=208;std::erase(old_host.features,std::string(character_input_feature));
        check(!compatibility_error(actor,old_host).empty(),"Character game accepted by old layered host.");
    }
    auto invalid_character_host=capable;invalid_character_host.services_bytes=208;
    check(!compatibility_error(baseline,invalid_character_host).empty(),"Host declared character capability without allocated tail.");
    auto duplicate_character=baseline;duplicate_character.services_bytes=216;duplicate_character.features.push_back(character_input_feature);duplicate_character.features.push_back(character_input_feature);
    check(!compatibility_error(duplicate_character,capable).empty(),"Duplicate character feature accepted.");
    auto layers_character_without_inertia=baseline;layers_character_without_inertia.services_bytes=216;
    layers_character_without_inertia.features.push_back(character_input_feature);layers_character_without_inertia.features.push_back(animation_layers_feature);
    check(!compatibility_error(layers_character_without_inertia,capable).empty(),"Character extent bypassed layer dependency.");
    // Navigation is an independent named opt-in: an opaque larger allocation
    // never grants animation, character input, or a missing world binding.
    auto navigation=baseline;navigation.services_bytes=224;navigation.features.push_back(navigation_feature);
    // Independent historical host, not a truncated current availability DTO.
    Contract synthetic;synthetic.services_bytes=224;
    synthetic.features={baseline_feature,persistence_feature,collections_feature,
        animation_feature,animation_layers_feature,character_input_feature,navigation_feature};
    check(compatibility_error(navigation,synthetic).empty(),"Independent navigation profile rejected.");
    check(!compatibility_error(navigation,available_contract(false)).empty(),"Unbound runtime grants navigation.");
    check((std::find(capable.features.begin(),capable.features.end(),navigation_feature)!=capable.features.end())==runtime_navigation_available(),"Navigation advertisement differs from actual runtime backend.");
    for(unsigned features=0;features<8;++features) {
        auto required=navigation;
        if(features&1)required.features.push_back(character_input_feature);
        if(features&2)required.features.push_back(animation_feature);
        if(features&4)required.features.push_back(animation_layers_feature);
        const bool valid=!(features&4) || bool(features&2);
        check(compatibility_error(required,synthetic).empty()==valid,"Navigation profile bypassed named intermediate permissions.");
        for(unsigned bytes:{176u,192u,208u,216u,223u,225u,256u}) {
            auto bad=required;bad.services_bytes=bytes;check(!compatibility_error(bad,synthetic).empty(),"Navigation requirement accepted wrong extent.");
        }
    }
    auto opaque=synthetic;std::erase(opaque.features,std::string(navigation_feature));
    check(!compatibility_error(navigation,opaque).empty(),"Opaque extent granted unnamed navigation.");
    auto short_navigation=synthetic;short_navigation.services_bytes=216;
    check(!compatibility_error(baseline,short_navigation).empty(),"Navigation capability advertised without allocation.");
    auto duplicate_navigation=navigation;duplicate_navigation.features.push_back(navigation_feature);
    check(!compatibility_error(duplicate_navigation,synthetic).empty(),"Duplicate navigation feature accepted.");
    auto larger=synthetic;larger.services_bytes=256;larger.features.push_back("future_available_v1");
    check(compatibility_error(navigation,larger).empty(),"Future available extent broke current navigation requirement.");
    auto navigation_only=baseline;navigation_only.services_bytes=224;navigation_only.features.push_back(navigation_feature);
    check(compatibility_error(navigation,navigation_only).empty(),"Navigation requires unrelated optional services.");
    auto navigation_character=navigation;navigation_character.features.push_back(character_input_feature);
    check(!compatibility_error(navigation_character,navigation_only).empty(),"Navigation allocation granted undeclared character input.");
    auto instances=baseline;instances.services_bytes=232;instances.features.push_back(instances_feature);
    check(compatibility_error(instances,capable).empty(),"Named instance extension rejected.");
    auto instances_only=instances;
    check(compatibility_error(instances,instances_only).empty(),"Instance resolver requires unrelated optional services.");
    for(unsigned combination=0;combination<16;++combination) {
        auto required=instances;
        if(combination&1)required.features.push_back(character_input_feature);
        if(combination&2)required.features.push_back(animation_feature);
        if(combination&4)required.features.push_back(animation_layers_feature);
        if(combination&8)required.features.push_back(navigation_feature);
        auto all=capable;
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        const bool valid=!(combination&4) || bool(combination&2);
        check(compatibility_error(required,all).empty()==valid,"Instance prefix bypassed an independent feature dependency.");
        for(unsigned size:{176u,192u,208u,216u,224u,231u,233u,256u}) {
            auto bad=required;bad.services_bytes=size;
            check(!compatibility_error(bad,all).empty(),"Instance requirement accepted wrong prefix extent.");
        }
    }
    auto no_instances=capable;std::erase(no_instances.features,std::string(instances_feature));
    check(!compatibility_error(instances,no_instances).empty(),"Opaque extent grants unnamed instance resolver.");
    auto short_instances=instances_only;short_instances.services_bytes=224;
    check(!compatibility_error(baseline,short_instances).empty(),"Instance capability advertised without allocation.");
    auto duplicate_instances=instances;duplicate_instances.features.push_back(instances_feature);
    check(!compatibility_error(duplicate_instances,capable).empty(),"Duplicate instance requirement accepted.");
    auto future_instances=legacy400;future_instances.services_bytes=400;future_instances.features.push_back("future_available_v1");
    check(compatibility_error(instances,future_instances).empty(),"Larger same-epoch host rejects instance prefix.");
    auto preferences=baseline;preferences.services_bytes=256;preferences.features.push_back(player_preferences_feature);
    check(compatibility_error(preferences,capable).empty() && compatibility_error(preferences,preferences).empty(),
        "Independent preference extension rejected or requires unrelated services.");
    auto no_preferences=capable;std::erase(no_preferences.features,std::string(player_preferences_feature));
    check(!compatibility_error(preferences,no_preferences).empty(),"Opaque extent granted unnamed preferences.");
    auto short_preferences=preferences;short_preferences.services_bytes=232;
    check(!compatibility_error(preferences,short_preferences).empty() && !compatibility_error(baseline,short_preferences).empty(),
        "Preference callbacks advertised/read beyond allocated prefix.");
    auto duplicate_preferences=preferences;duplicate_preferences.features.push_back(player_preferences_feature);
    check(!compatibility_error(duplicate_preferences,capable).empty(),"Duplicate preference feature accepted.");
    auto actions=baseline;actions.services_bytes=264;actions.features.push_back(input_actions_feature);
    check(compatibility_error(actions,capable).empty() && compatibility_error(actions,actions).empty(),
        "Input action observations require an unrelated service feature.");
    auto unnamed_actions=capable;std::erase(unnamed_actions.features,std::string(input_actions_feature));
    check(!compatibility_error(actions,unnamed_actions).empty(),"Opaque extent granted undeclared input actions.");
    auto short_actions=actions;short_actions.services_bytes=256;
    check(!compatibility_error(actions,short_actions).empty() && !compatibility_error(baseline,short_actions).empty(),
        "Input actions advertised/read beyond the allocated prefix.");
    for(unsigned combination=0;combination<64;++combination) {
        auto required=actions,all=capable;
        if(combination&1)required.features.push_back(animation_feature);
        if(combination&2)required.features.push_back(animation_layers_feature);
        if(combination&4)required.features.push_back(character_input_feature);
        if(combination&8)required.features.push_back(navigation_feature);
        if(combination&16)required.features.push_back(instances_feature);
        if(combination&32)required.features.push_back(player_preferences_feature);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(combination&2) || bool(combination&1)),
            "Action extent bypassed an independently negotiated feature dependency.");
        for(unsigned bytes:{176u,192u,208u,216u,224u,232u,256u,263u,265u,272u}) {
            auto wrong=required;wrong.services_bytes=bytes;
            check(!compatibility_error(wrong,all).empty(),"Input action requirement accepted a wrong extent.");
        }
    }
    auto duplicate_actions=actions;duplicate_actions.features.push_back(input_actions_feature);
    check(!compatibility_error(duplicate_actions,capable).empty(),"Duplicate action feature accepted.");
    auto regions=baseline;regions.services_bytes=272;regions.features.push_back(hit_regions_feature);
    check(compatibility_error(regions,regions).empty() && compatibility_error(regions,capable).empty(),"Hit regions require an unrelated feature.");
    auto unnamed_regions=capable;std::erase(unnamed_regions.features,std::string(hit_regions_feature));
    check(!compatibility_error(regions,unnamed_regions).empty(),"Opaque extent granted hit regions.");
    auto short_regions=regions;short_regions.services_bytes=264;
    check(!compatibility_error(baseline,short_regions).empty(),"Hit region capability advertised past allocation.");
    auto duplicate_regions=regions;duplicate_regions.features.push_back(hit_regions_feature);
    check(!compatibility_error(duplicate_regions,capable).empty(),"Duplicate hit regions accepted.");
    for(unsigned combination=0;combination<128;++combination) {
        auto required=regions,all=capable;
        const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,navigation_feature,instances_feature,player_preferences_feature,input_actions_feature};
        for(unsigned i=0;i<7;++i)if(combination&(1u<<i))required.features.push_back(optional[i]);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(combination&2) || bool(combination&1)),"Region prefix bypassed independent feature dependency.");
        for(unsigned bytes:{176u,192u,208u,216u,224u,232u,256u,264u,271u,273u}) {
            auto wrong=required;wrong.services_bytes=bytes;
            check(!compatibility_error(wrong,all).empty(),"Hit regions accepted a wrong prefix.");
        }
    }
    auto ik=baseline;ik.services_bytes=288;ik.features.push_back(two_bone_ik_feature);
    check(compatibility_error(ik,ik).empty() && compatibility_error(ik,capable).empty(),"IK requires unrelated features.");
    auto unnamed_ik=capable;std::erase(unnamed_ik.features,std::string(two_bone_ik_feature));
    check(!compatibility_error(ik,unnamed_ik).empty(),"Opaque extent granted IK.");
    auto short_ik=ik;short_ik.services_bytes=272;
    check(!compatibility_error(baseline,short_ik).empty(),"IK advertised past allocation.");
    auto duplicate_ik=ik;duplicate_ik.features.push_back(two_bone_ik_feature);
    check(!compatibility_error(duplicate_ik,capable).empty(),"Duplicate IK feature accepted.");
    for(unsigned combination=0;combination<256;++combination) {
        auto required=ik,all=capable;
        const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,navigation_feature,instances_feature,player_preferences_feature,input_actions_feature,hit_regions_feature};
        for(unsigned i=0;i<8;++i)if(combination&(1u<<i))required.features.push_back(optional[i]);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(combination&2) || bool(combination&1)),"IK prefix bypassed independent feature dependency.");
        for(unsigned bytes:{176u,192u,208u,216u,224u,232u,256u,264u,272u,280u,287u,289u}) {
            auto wrong=required;wrong.services_bytes=bytes;
            check(!compatibility_error(wrong,all).empty(),"IK accepted wrong prefix.");
        }
    }
    auto oriented=ik;oriented.services_bytes=352;oriented.features.push_back(two_bone_ik_orientation_feature);
    check(compatibility_error(oriented,oriented).empty() && compatibility_error(oriented,capable).empty(),"Oriented IK requires unrelated services.");
    auto point_only=capable;std::erase(point_only.features,std::string(two_bone_ik_orientation_feature));
    check(!compatibility_error(oriented,point_only).empty(),"Opaque extent grants unnamed IK orientation.");
    auto no_point=oriented;std::erase(no_point.features,std::string(two_bone_ik_feature));
    check(!compatibility_error(no_point,capable).empty(),"Orientation silently grants point IK rights.");
    for(unsigned bytes:{176u,288u,304u,320u,336u,344u,351u,353u}) {auto wrong=oriented;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong orientation prefix accepted.");}
    auto invalid_orientation_host=oriented;invalid_orientation_host.services_bytes=336;
    check(!compatibility_error(baseline,invalid_orientation_host).empty(),"Orientation advertised past readable extent.");
    auto missing_point_host=oriented;std::erase(missing_point_host.features,std::string(two_bone_ik_feature));
    check(!compatibility_error(baseline,missing_point_host).empty(),"Orientation advertised without point IK dependency.");
    auto duplicate_orientation=oriented;duplicate_orientation.features.push_back(two_bone_ik_orientation_feature);
    check(!compatibility_error(duplicate_orientation,capable).empty(),"Duplicate orientation feature accepted.");
    auto grounding=oriented;grounding.services_bytes=368;grounding.features.push_back(grounding_control_feature);
    check(compatibility_error(grounding,grounding).empty()&&compatibility_error(grounding,capable).empty(),"Grounding named prefix rejected.");
    check(compatibility_error(oriented,grounding).empty()&&compatibility_error(oriented,oriented).empty(),"Grounding broke legacy352 orientation host.");
    auto missing_grounding=capable;std::erase(missing_grounding.features,std::string(grounding_control_feature));
    check(!compatibility_error(grounding,missing_grounding).empty(),"Opaque extent granted grounding rights.");
    auto missing_orientation=grounding;std::erase(missing_orientation.features,std::string(two_bone_ik_orientation_feature));
    check(!compatibility_error(missing_orientation,capable).empty(),"Grounding omitted orientation dependency.");
    for(unsigned bytes:{176u,288u,336u,352u,360u,367u,369u}) {auto wrong=grounding;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong grounding prefix accepted.");}
    auto bad_grounding_host=grounding;bad_grounding_host.services_bytes=352;
    check(!compatibility_error(baseline,bad_grounding_host).empty(),"Grounding advertised beyond available extent.");
    auto missing_orientation_host=grounding;std::erase(missing_orientation_host.features,std::string(two_bone_ik_orientation_feature));
    check(!compatibility_error(baseline,missing_orientation_host).empty(),"Grounding host omitted orientation dependency.");
    auto duplicate_grounding=grounding;duplicate_grounding.features.push_back(grounding_control_feature);
    check(!compatibility_error(duplicate_grounding,capable).empty(),"Duplicate grounding feature accepted.");
    auto rate=animation;rate.services_bytes=376;rate.features.push_back(animation_rate_feature);
    check(compatibility_error(rate,rate).empty()&&compatibility_error(rate,capable).empty(),"Named animation rate prefix rejected.");
    check(compatibility_error(grounding,capable).empty()&&compatibility_error(grounding,grounding).empty(),"Rate broke retained368 grounding contract.");
    auto no_rate=capable;std::erase(no_rate.features,std::string(animation_rate_feature));
    check(!compatibility_error(rate,no_rate).empty(),"Opaque extent granted unnamed rate feature.");
    auto rate_without_inertial=rate;std::erase(rate_without_inertial.features,std::string(animation_feature));
    check(!compatibility_error(rate_without_inertial,capable).empty()&&!compatibility_error(baseline,rate_without_inertial).empty(),"Rate omitted inertial feature dependency.");
    for(unsigned bytes:{176u,192u,352u,368u,375u,377u}) {auto wrong=rate;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong rate prefix accepted.");}
    auto short_rate_host=rate;short_rate_host.services_bytes=368;
    check(!compatibility_error(baseline,short_rate_host).empty(),"Rate advertised beyond allocation.");
    auto duplicate_rate=rate;duplicate_rate.features.push_back(animation_rate_feature);
    check(!compatibility_error(duplicate_rate,capable).empty(),"Duplicate rate feature accepted.");
    auto physical=baseline;physical.services_bytes=424;physical.features.push_back(physical_rig_feature);
    check(compatibility_error(physical,capable).empty() && compatibility_error(physical,physical).empty(),"Independent physical424 requirement rejected.");
    check(!compatibility_error(physical,legacy400).empty(),"Old400 host granted physical424 requirement.");
    auto lying400=legacy400;lying400.features.push_back(physical_rig_feature);
    check(!compatibility_error(baseline,lying400).empty(),"400-byte host advertised unallocated physical callbacks.");
    auto future_physical=old_attachment_host;future_physical.services_bytes=432;future_physical.features.push_back("future_available_v1");
    check(!compatibility_error(physical,future_physical).empty(),"432-byte host advertised unallocated drive callbacks.");
    std::erase(future_physical.features,std::string(physical_rig_drive_feature));
    check(!compatibility_error(physical,future_physical).empty(),"432-byte host advertised unallocated physical animation callbacks.");
    std::erase(future_physical.features,std::string(physical_rig_animation_feature));
    check(!compatibility_error(physical,future_physical).empty(),"432-byte host advertised unallocated physical recovery callbacks.");
    std::erase(future_physical.features,std::string(physical_recovery_feature));
    check(compatibility_error(physical,future_physical).empty(),"Larger432 same-epoch allocation rejected physical424 requirement.");
    auto capsule=baseline;capsule.services_bytes=400;capsule.features.push_back(capsule_cast_feature);
    check(compatibility_error(capsule,capsule).empty() && compatibility_error(capsule,capable).empty(),"Independent capsule requirement rejected.");
    check(compatibility_error(capsule,legacy400).empty(),"Old400 capsule requirement no longer works with explicit old400 host.");
    auto missing_capsule=capable;std::erase(missing_capsule.features,std::string(capsule_cast_feature));
    check(!compatibility_error(capsule,missing_capsule).empty(),"Opaque extent granted undeclared capsule casts.");
    for(unsigned bytes:{176u,376u,392u,399u,401u}){auto wrong=capsule;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong capsule prefix accepted.");}
    auto unnamed_capsule=capsule;unnamed_capsule.features={baseline_feature};check(!compatibility_error(unnamed_capsule,capable).empty(),"Unnamed400-byte requirement accepted.");
    auto duplicate_capsule=capsule;duplicate_capsule.features.push_back(capsule_cast_feature);check(!compatibility_error(duplicate_capsule,capable).empty(),"Duplicate capsule feature accepted.");
    auto short_capsule_host=capsule;short_capsule_host.services_bytes=399;check(!compatibility_error(baseline,short_capsule_host).empty(),"Capsule availability lacks allocated callback.");
    auto pose=baseline;pose.services_bytes=392;pose.features.push_back(camera_pose_feature);
    check(compatibility_error(pose,pose).empty() && compatibility_error(pose,capable).empty(),"Independent camera pose requires unrelated features.");
    auto unnamed_pose=capable;std::erase(unnamed_pose.features,std::string(camera_pose_feature));
    check(!compatibility_error(pose,unnamed_pose).empty(),"Opaque extent grants unnamed camera pose.");
    for(unsigned bytes:{176u,192u,320u,336u,352u,368u,376u,384u,391u,393u}) {
        auto wrong=pose;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong camera pose prefix accepted.");
    }
    auto short_pose=pose;short_pose.services_bytes=384;
    check(!compatibility_error(baseline,short_pose).empty(),"Camera pose advertised beyond its allocation.");
    auto duplicate_pose=pose;duplicate_pose.features.push_back(camera_pose_feature);
    check(!compatibility_error(duplicate_pose,capable).empty(),"Duplicate camera pose feature accepted.");
    for(unsigned mask=0;mask<256;++mask) {
        auto requested=pose;const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,input_actions_feature,hit_regions_feature,camera_lens_feature,character_stance_feature,animation_rate_feature};
        for(unsigned bit=0;bit<8;++bit)if(mask&(1u<<bit))requested.features.push_back(optional[bit]);
        const bool valid=(!(mask&2) || bool(mask&1)) && (!(mask&128) || bool(mask&1));
        check(compatibility_error(requested,capable).empty()==valid,"Camera pose extent bypassed older feature dependencies.");
    }
    auto retained_rate=legacy400;std::erase(retained_rate.features,std::string(capsule_cast_feature));retained_rate.services_bytes=376;std::erase(retained_rate.features,std::string(camera_pose_feature));
    check(compatibility_error(rate,retained_rate).empty() && compatibility_error(baseline,retained_rate).empty(),"New camera pose broke actual old376 service metadata.");
    check(!compatibility_error(pose,retained_rate).empty(),"Old376 host grants new camera pose.");
    auto stance=baseline;stance.services_bytes=336;stance.features.push_back(character_stance_feature);
    check(compatibility_error(stance,stance).empty() && compatibility_error(stance,capable).empty(),"Independent stance profile gained unrelated dependencies.");
    auto unnamed_stance=capable;std::erase(unnamed_stance.features,std::string(character_stance_feature));
    check(!compatibility_error(stance,unnamed_stance).empty(),"Opaque extent grants stance rights.");
    for(unsigned bytes:{176u,304u,320u,328u,335u,337u}) {auto wrong=stance;wrong.services_bytes=bytes;check(!compatibility_error(wrong,capable).empty(),"Wrong stance prefix accepted.");}
    auto short_stance=stance;short_stance.services_bytes=328;
    check(!compatibility_error(baseline,short_stance).empty(),"Advertised stance exceeds its allocation.");
    for(unsigned mask=0;mask<2048;++mask) {
        auto required=stance,all=capable;
        const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,navigation_feature,instances_feature,player_preferences_feature,input_actions_feature,hit_regions_feature,two_bone_ik_feature,root_motion_feature,camera_lens_feature};
        for(unsigned i=0;i<11;++i)if(mask&(1u<<i))required.features.push_back(optional[i]);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(mask&2) || bool(mask&1)),"Stance prefix bypassed independent older-marker rights.");
    }
    auto lens=baseline;lens.services_bytes=320;lens.features.push_back(camera_lens_feature);
    check(compatibility_error(lens,lens).empty() && compatibility_error(lens,capable).empty(),"Camera lenses require unrelated features.");
    auto unnamed_lens=capable;std::erase(unnamed_lens.features,std::string(camera_lens_feature));
    check(!compatibility_error(lens,unnamed_lens).empty(),"Opaque extent grants unnamed camera lenses.");
    auto short_lens=lens;short_lens.services_bytes=312;
    check(!compatibility_error(baseline,short_lens).empty(),"Camera lens capability exceeds allocation.");
    auto duplicate_lens=lens;duplicate_lens.features.push_back(camera_lens_feature);
    check(!compatibility_error(duplicate_lens,capable).empty(),"Duplicate camera lens feature accepted.");
    for(unsigned combination=0;combination<1024;++combination) {
        auto required=lens,all=capable;
        const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,navigation_feature,instances_feature,player_preferences_feature,input_actions_feature,hit_regions_feature,two_bone_ik_feature,root_motion_feature};
        for(unsigned i=0;i<10;++i)if(combination&(1u<<i))required.features.push_back(optional[i]);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(combination&2) || bool(combination&1)),"Camera lens prefix bypassed independent dependency.");
        for(unsigned bytes:{176u,256u,288u,304u,312u,319u,321u}) {
            auto wrong=required;wrong.services_bytes=bytes;
            check(!compatibility_error(wrong,all).empty(),"Camera lens game accepted a wrong prefix.");
        }
    }
    auto root=baseline;root.services_bytes=304;root.features.push_back(root_motion_feature);
    check(compatibility_error(root,root).empty() && compatibility_error(root,capable).empty(),"Root motion requires unrelated features.");
    auto unnamed_root=capable;std::erase(unnamed_root.features,std::string(root_motion_feature));
    check(!compatibility_error(root,unnamed_root).empty(),"Opaque extent granted root motion.");
    auto short_root=root;short_root.services_bytes=288;
    check(!compatibility_error(baseline,short_root).empty(),"Root motion advertised beyond allocation.");
    auto duplicate_root=root;duplicate_root.features.push_back(root_motion_feature);
    check(!compatibility_error(duplicate_root,capable).empty(),"Duplicate root motion accepted.");
    for(unsigned combination=0;combination<512;++combination) {
        auto required=root,all=capable;
        const char* optional[]{animation_feature,animation_layers_feature,character_input_feature,navigation_feature,instances_feature,player_preferences_feature,input_actions_feature,hit_regions_feature,two_bone_ik_feature};
        for(unsigned i=0;i<9;++i)if(combination&(1u<<i))required.features.push_back(optional[i]);
        if(std::find(all.features.begin(),all.features.end(),navigation_feature)==all.features.end())all.features.push_back(navigation_feature);
        check(compatibility_error(required,all).empty()==(!(combination&2) || bool(combination&1)),"Root prefix bypassed independent dependency.");
        for(unsigned bytes:{176u,192u,208u,216u,224u,232u,256u,264u,272u,288u,296u,303u,305u}) {
            auto wrong=required;wrong.services_bytes=bytes;
            check(!compatibility_error(wrong,all).empty(),"Root motion accepted wrong prefix.");
        }
    }
    Host context;auto source=host(context);const auto copy=source;
    auto view=baseline_view(source.services);check(view.version==7 && view.bytes==176 && view.context==&context && view.control_request==source.services.control_request,"Baseline view lost prefix semantics.");
    auto expected=source.services;expected.bytes=176;check(std::memcmp(&view,&expected,176)==0,"Baseline view changed callback prefix.");
    source.opaque.fill(0x5a);auto second=baseline_view(source.services);check(std::memcmp(&view,&second,176)==0,"Opaque tail influenced baseline view.");
    check(copy.services.bytes==240 && source.services.bytes==240,"Adapter mutated host extent.");
    PoimaGameAnimationServicesV1 typed{};typed.baseline=source.services;typed.baseline.bytes=sizeof(typed);
    typed.animation_get_extended=[](void*,const PoimaEntityId*,PoimaGameAnimationStateV1*,PoimaGameError*)->int32_t{return -1;};
    typed.animation_set_extended=[](void*,const PoimaGameAnimationCommandV1*,PoimaGameError*)->int32_t{return -1;};
    const auto typed_before=typed;const auto legacy_from_typed=baseline_view(typed.baseline);
    check(std::memcmp(&legacy_from_typed,&view,176)==0,"Actual typed extension changed the legacy callback prefix.");
    check(std::memcmp(&typed,&typed_before,sizeof(typed))==0,"Legacy view mutated the typed extension.");
    typed.animation_get_extended=nullptr;typed.animation_set_extended=nullptr;
    const auto legacy_without_tail=baseline_view(typed.baseline);
    check(std::memcmp(&legacy_without_tail,&legacy_from_typed,176)==0,"Baseline view interpreted extension callback slots.");
    PoimaGameCameraPoseServicesV1 newest{};
    std::memcpy(&newest,&typed,sizeof(typed));
    auto& newest_base=newest.animation_rate.grounding.orientation.character_stance.camera_lens.root_motion.ik.regions.actions.preferences.instances.navigation.character.animation.animation.baseline;
    newest_base.bytes=sizeof(newest);
    newest.camera_pose_get=[](void*,const PoimaEntityId*,PoimaGameCameraPoseStateV1*,PoimaGameError*)->int32_t{return -1;};
    newest.camera_pose_set=[](void*,const PoimaGameCameraPoseCommandV1*,PoimaGameError*)->int32_t{return -1;};
    const auto newest_before=newest;const auto newest_legacy=baseline_view(newest_base);
    check(std::memcmp(&newest_legacy,&view,176)==0 && std::memcmp(&newest,&newest_before,sizeof(newest))==0,"Camera pose tail altered or mutated the baseline service view.");
    PoimaGameCapsuleQueryServicesV1 capsule_table{};capsule_table.camera_pose=newest;
    auto& capsule_base=capsule_table.camera_pose.animation_rate.grounding.orientation.character_stance.camera_lens.root_motion.ik.regions.actions.preferences.instances.navigation.character.animation.animation.baseline;
    capsule_base.bytes=400;capsule_table.capsule_cast=[](void*,const PoimaGameCapsuleCastRequestV1*,PoimaGameCapsuleCastResultV1*,PoimaGameError*)->int32_t{return -1;};
    const auto capsule_before=capsule_table;const auto capsule_legacy=baseline_view(capsule_base);
    check(std::memcmp(&capsule_legacy,&view,176)==0 && std::memcmp(&capsule_table,&capsule_before,400)==0,"Capsule tail changed legacy view or source bytes.");
    source.services.bytes=175;rejects([&]{baseline_view(source.services);});source.services.bytes=240;source.services.version=8;rejects([&]{baseline_view(source.services);});
}
void compiled(const GameplayConfig& config) {
    Gameplay game(config);Host context;auto source=host(context);const auto before=game.state();
    // Validation must happen before entering either old compiled callback.
    for(auto [version,bytes]:{std::pair{7u,175u},std::pair{8u,240u}}) {
        source.services.version=version;source.services.bytes=bytes;
        rejects([&]{game.tick(source.services,{},11);});rejects([&]{game.control(source.services,11);});
        check(game.state()==before && context.events==0 && context.reads==0 && context.requests==0,"Rejected ABI entered game or mutated state.");
    }
    source.services.version=7;source.services.bytes=sizeof(source);
    game.tick(source.services,{},11);game.control(source.services,11);
    const auto values=nlohmann::json::parse(game.inspect()).at("values");
    check(values.at("Ticks")==1 && values.at("ControlCalls")==1 && values.at("LastAction")==4 && values.at("SeenTick")=="11" && values.at("SeenSequence")=="42","Old compiled Tick/Control did not observe baseline service semantics.");
    check(context.reads==1 && context.events==1 && context.requests==1,"Old compiled service callbacks not invoked exactly once.");
    check(source.services.bytes==sizeof(source) && std::all_of(source.opaque.begin(),source.opaque.end(),[](auto byte){return byte==0xa5;}),"Adapter/game wrote opaque host tail.");
}
}
int main(int argc,char** argv) {try {
    policy();const bool native=argc==3 && std::string(argv[1])=="--native";
    check(argc==1 || argc==4 || native,"Usage: gameplay-compatibility-test [HOSTFXR BRIDGE ASSEMBLY | --native DESCRIPTOR]");
    if(argc!=1) {
        GameplayConfig config;
        if(native) {const auto artifact=load_native_gameplay_artifact(argv[2]);config.native_aot=true;config.native_library=artifact.library;config.native_sha256=artifact.library_sha256;config.native_schema=artifact.schema;config.type=artifact.type;}
        else {config.hostfxr=argv[1];config.bridge=argv[2];config.assembly=argv[3];config.type="Poima.Tests.ManagedUiGame";}
        check(config.type=="Poima.Tests.ManagedUiGame","Wrong preserved compatibility fixture.");compiled(config);
    }
    std::cout<<"Compatibility policy and bounded legacy view passed"<<(argc==1?" (policy only)":native?" with compiled NativeAOT Tick/Control":" with compiled CoreCLR Tick/Control")<<".\n";return 0;
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}
