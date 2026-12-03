// SPDX-License-Identifier: Apache-2.0
// Included in Runtime::Impl; runs on the owner after final contact sampling.
    using FootstepKey=std::pair<std::string,std::uint32_t>;
    std::map<FootstepKey,RuntimeFootstepProfile> footstep_profiles;
    std::map<FootstepKey,RuntimeFootstepState> footstep_states;
    bool footstep_releases_enabled=false;
    // Covers one tick of travel between bounded source and anchor positions.
    static constexpr double max_foot_release_speed_m_s=500e6;

    static bool definition_has_footsteps(const RuntimeDefinition& definition) {
        return std::ranges::any_of(definition.entities,[](const auto& entity) {
            return entity.animation_rig && std::ranges::any_of(entity.animation_rig->ik,[](const auto& chain) {
                return chain.footsteps.has_value();
            });
        });
    }
    void initialize_footsteps() {
        const auto validate_route=[&](const RuntimeFootstepRoute& route) {
            require(!route.emitters.empty() && route.emitters.size()<=max_footstep_takes &&
                std::isfinite(route.gain) && route.gain>0 && route.gain<=4,"Invalid footstep take route.");
            std::set<std::string> assets;
            for(const auto& id:route.emitters) {
                const auto* emitter=registry.try_get<AudioEmitter>(find(id));
                require(emitter && emitter->enabled && !emitter->loop && !emitter->water_flow &&
                    emitter->clip && !emitter->clip->samples.empty() && assets.insert(emitter->asset).second,
                    "Footstep route requires distinct loaded takes on enabled nonlooping AudioEmitters.");
            }
        };
        for(const auto& [id,entity]:topology->definitions) {
            if(!entity.animation_rig)continue;
            for(const auto& chain:entity.animation_rig->ik) {
                if(!chain.footsteps)continue;
                const auto& profile=*chain.footsteps;
                require(chain.grounding && chain.grounding->plant_lock && (profile.fallback || !profile.by_surface.empty()) &&
                    profile.by_surface.size()<=max_footstep_routes && std::isfinite(profile.min_weight) &&
                    profile.min_weight>=0 && profile.min_weight<=1 && footstep_profiles.size()<64,
                    "Invalid planted footstep profile or world foot budget.");
                for(const auto& [surface,route]:profile.by_surface) {
                    require(valid_collision_surface(surface),"Invalid footstep surface.");
                    validate_route(route);
                }
                if(profile.fallback)validate_route(*profile.fallback);
                if(profile.release) {
                    require((profile.release->fallback || !profile.release->by_surface.empty()) &&
                        profile.release->by_surface.size()<=max_footstep_routes &&
                        profile.release->min_upward_speed_m_s>=.01 && profile.release->min_upward_speed_m_s<=20,
                        "Invalid foot release profile.");
                    const auto check_cue=[&](const RuntimeFootReleaseCue& cue) {
                        const auto* emitter=registry.try_get<AudioEmitter>(find(cue.emitter));
                        require(emitter && emitter->enabled && !emitter->loop && !emitter->has_gain_modulation() &&
                            emitter->clip && !emitter->clip->samples.empty() && cue.gain>=.001f && cue.gain<=1,
                            "Foot release requires a loaded unmodulated one-shot cue.");
                    };
                    for(const auto& [surface,cue]:profile.release->by_surface) {
                        require(valid_collision_surface(surface),"Invalid foot release collision surface.");
                        check_cue(cue);
                    }
                    if(profile.release->fallback)check_cue(*profile.release->fallback);
                    footstep_releases_enabled=true;
                }
                footstep_profiles.emplace(FootstepKey{id,chain.slot},profile);
                footstep_states[FootstepKey{id,chain.slot}].release_enabled=profile.release.has_value();
            }
        }
    }
    static const RuntimeFootstepRoute* footstep_route(const RuntimeFootstepProfile& profile,std::string_view route) {
        if(route.empty())return profile.fallback ? &*profile.fallback : nullptr;
        const auto found=profile.by_surface.find(route);
        return found==profile.by_surface.end() ? nullptr : &found->second;
    }
    static std::uint64_t footstep_random(std::uint32_t seed,const FootstepKey& key,std::string_view route,
        std::uint64_t plays) {
        // Byte-wise route hash and SplitMix64 finalizer. Unsigned overflow is
        // intentional. No runtime hash seed, floating time or process RNG.
        std::uint64_t value=14695981039346656037ULL ^ seed;
        for(unsigned char byte:key.first) {value^=byte;value*=1099511628211ULL;}
        value^=key.second;value*=1099511628211ULL;
        for(unsigned char byte:route) {value^=byte;value*=1099511628211ULL;}
        value+=0x9e3779b97f4a7c15ULL*(plays+1);
        value=(value^(value>>30))*0xbf58476d1ce4e5b9ULL;
        value=(value^(value>>27))*0x94d049bb133111ebULL;
        return value^(value>>31);
    }
    static std::string_view footstep_surface(const RuntimeEntityDefinition& support) {
        if(support.mesh_collider)return support.mesh_collider->surface;
        if(support.collider)return support.collider->surface;
        return {};
    }
    static const RuntimeFootReleaseCue* foot_release_cue(const RuntimeFootReleaseProfile& release,std::string_view surface) {
        const auto found=release.by_surface.find(surface);
        if(found!=release.by_surface.end())return &found->second;
        return release.fallback ? &*release.fallback : nullptr;
    }
    static double sole_height_from_anchor(const std::array<double,3>& sole,const std::array<double,3>& anchor,
        const std::array<double,3>& normal) {
        double height=0;
        for(std::size_t axis=0;axis<3;++axis)height+=(sole[axis]-anchor[axis])*normal[axis];
        return height;
    }
    struct FootstepLift {
        const FootstepKey* key;
        RuntimeFootPlantAnchor anchor;
        double previous_height;
    };
    std::vector<FootstepLift> prepare_footstep_releases() const {
        std::vector<FootstepLift> lifts;
        if(!footstep_releases_enabled)return lifts;
        std::array<RuntimeFootPlantObservation,64> storage{};
        const auto observations=std::span(storage).first(animations->foot_plant_observations(storage));
        for(const auto& foot:observations) {
            const auto& g=*foot.state;
            if(g.decision_tick!=tick || g.status!="contact" || !g.planting)continue;
            const auto& plant=*g.planting;
            if(plant.status!="locked" || !plant.anchor || !plant.target_sole || !plant.target_normal)continue;
            const auto profile=footstep_profiles.find({std::string(foot.rig),foot.slot});
            if(profile==footstep_profiles.end() || !profile->second.release)continue;
            lifts.push_back({&profile->first,*plant.anchor,
                sole_height_from_anchor(g.input_sole,*plant.target_sole,*plant.target_normal)});
        }
        return lifts;
    }
    bool footstep_voice_available(std::optional<std::size_t>& count) const {
        if(!count) {
            const auto sample=tick*audio_tick_frames;
            count=static_cast<std::size_t>(std::ranges::count_if(sounds.voices(),[&](const auto& voice) {
                return voice.emitting(sample);
            }));
        }
        return *count<max_emitting_sound_voices && sounds.next_id()<9007199254740991ULL;
    }
    void release_footsteps(std::span<const FootstepLift> lifts,std::span<const RuntimeFootPlantObservation> observations,
                           std::optional<std::size_t>& voice_count) {
        for(const auto& lift:lifts) {
            const auto found=std::ranges::find_if(observations,[&](const auto& foot) {
                return foot.rig==lift.key->first && foot.slot==lift.key->second;
            });
            if(found==observations.end())continue;
            const auto& g=*found->state;
            if(g.decision_tick!=tick || g.status!="lifted" || !g.planting ||
                g.planting->status!="lifted" || g.planting->anchor)continue;
            const auto frame=rigid_contact_support_frame(lift.anchor.support);
            if(!frame)continue;
            std::array<double,3> point{},normal{};
            for(std::size_t axis=0;axis<3;++axis) {
                point[axis]=(*frame)[12+axis];
                for(std::size_t col=0;col<3;++col) {
                    point[axis]+=(*frame)[4*col+axis]*lift.anchor.local_point[col];
                    normal[axis]+=(*frame)[4*col+axis]*lift.anchor.local_normal[col];
                }
            }
            if(!std::ranges::all_of(point,[](double x){return std::isfinite(x) && std::abs(x)<=1e6;}))continue;
            const auto height=sole_height_from_anchor(g.input_sole,point,normal);
            const auto speed=(height-lift.previous_height)/Runtime::fixed_dt;
            if(!std::isfinite(speed) || std::abs(speed)>max_foot_release_speed_m_s)continue;
            auto& release=footstep_states.at(*lift.key).last_release.emplace();
            auto& event=release.cue;
            event.tick=tick;
            event.support=lift.anchor.support;
            event.surface=footstep_surface(topology->definitions.at(event.support));
            event.position=point;
            release.acquired_tick=lift.anchor.acquired_tick;
            release.upward_speed_m_s=speed;
            const auto& profile=*footstep_profiles.at(*lift.key).release;
            const auto* cue=foot_release_cue(profile,event.surface);
            if(!cue) {event.reason="unmapped_surface";continue;}
            if(release.upward_speed_m_s<profile.min_upward_speed_m_s) {event.reason="speed_below_threshold";continue;}
            if(!footstep_voice_available(voice_count)) {event.reason="voice_budget";continue;}
            event.voice=play_sound(cue->emitter,cue->gain);
            event.emitter=cue->emitter;
            event.reason="played";
            event.gain=cue->gain;
            ++*voice_count;
        }
    }
    void step_footsteps(std::span<const FootstepLift> lifts) {
        if(footstep_profiles.empty())return;
        std::array<RuntimeFootPlantObservation,64> storage{};
        const auto observations=std::span(storage).first(animations->foot_plant_observations(storage));
        std::optional<std::size_t> voice_count;
        for(const auto& observation:observations) {
            const auto& g=*observation.state;
            if(g.decision_tick!=tick || g.status!="contact" || !g.hit || !g.planting ||
                g.planting->status!="locked" || !g.planting->position_error || !g.planting->anchor ||
                g.planting->anchor->acquired_tick!=tick)continue;
            const FootstepKey key{std::string(observation.rig),observation.slot};
            const auto authored=footstep_profiles.find(key);
            if(authored==footstep_profiles.end())continue;
            const auto& profile=authored->second;
            const auto& anchor=*g.planting->anchor;
            require(g.hit->entity==anchor.support,"A new foot plant requires its committed support hit.");
            auto& foot=footstep_states.at(key);
            if(foot.last_acquisition && foot.last_acquisition->tick==tick)continue;
            const auto surface=footstep_surface(topology->definitions.at(anchor.support));
            auto& event=foot.last_acquisition.emplace();
            event.tick=tick;event.support=anchor.support;event.surface=surface;event.position=g.hit->position;
            std::string route_key;
            if(profile.by_surface.contains(surface))route_key=surface;
            const auto* route=footstep_route(profile,route_key);
            if(!route) {event.reason="unmapped_surface";continue;}
            if(g.weight<profile.min_weight || g.weight<=0) {event.reason="weight_below_threshold";continue;}
            const auto gain=static_cast<float>(route->gain*g.weight);
            if(gain<=0) {event.reason="weight_below_threshold";continue;}
            if(!footstep_voice_available(voice_count)) {
                event.reason="voice_budget";continue;
            }
            auto& selection=foot.selections[route_key];
            const auto count=route->emitters.size();
            auto selected=std::size_t{0};
            if(count>1) {
                const auto random=footstep_random(profile.seed,key,route_key,selection.plays);
                const auto avoid_previous=selection.plays!=0;
                selected=static_cast<std::size_t>(random%(count-(avoid_previous ? 1u : 0u)));
                if(avoid_previous && selected>=selection.take)++selected;
            }
            event.emitter=route->emitters[selected];
            event.voice=play_sound(*event.emitter,gain);
            event.reason="played";event.gain=gain;
            selection.take=selected;++selection.plays;++*voice_count;
        }
        release_footsteps(lifts,observations,voice_count);
    }
    nlohmann::json archive_footsteps() const;
    void restore_footsteps(const nlohmann::json&);
