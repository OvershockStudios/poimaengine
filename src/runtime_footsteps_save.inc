// SPDX-License-Identifier: Apache-2.0
namespace {
SaveJson footstep_event_json(const RuntimeFootstepEvent& event) {
    return {{"tick",event.tick},{"support",event.support},{"surface",event.surface},
        {"position_m",event.position},{"reason",event.reason},{"gain",event.gain},
        {"emitter",event.emitter ? SaveJson(*event.emitter) : SaveJson(nullptr)},
        {"voice",event.voice ? SaveJson(*event.voice) : SaveJson(nullptr)}};
}
}
SaveJson Runtime::Impl::archive_footsteps() const {
    auto rows=SaveJson::array();
    for(const auto& [key,foot]:footstep_states) {
        auto routes=SaveJson::array();
        for(const auto& [name,route]:foot.selections)
            routes.push_back({{"surface",name},{"plays",route.plays},{"take",route.take}});
        rows.push_back({{"rig",key.first},{"slot",key.second},{"routes",std::move(routes)},
            {"last_acquisition",foot.last_acquisition ? footstep_event_json(*foot.last_acquisition) : SaveJson(nullptr)}});
        if(foot.release_enabled) {
            const auto& release=foot.last_release;
            rows.back()["last_release"]=release ? SaveJson{{"cue",footstep_event_json(release->cue)},
                {"acquired_tick",release->acquired_tick},{"upward_speed_m_s",release->upward_speed_m_s}} : SaveJson(nullptr);
        }
    }
    return {{"version",1},{"feet",std::move(rows)}};
}
void Runtime::Impl::restore_footsteps(const SaveJson& extension) {
    save_fields(extension,{"version","feet"});
    const auto& rows=extension.at("feet");
    require(save_integer(extension.at("version"))==1 && rows.is_array() && rows.size()==footstep_states.size(),
        "Saved footstep membership or version differs from frozen content.");
    auto input=rows.begin();
    for(auto& [key,state]:footstep_states) {
        const auto& row=*input++;
        if(state.release_enabled)save_fields(row,{"rig","slot","routes","last_acquisition","last_release"});
        else save_fields(row,{"rig","slot","routes","last_acquisition"});
        require(row.at("rig")==key.first && save_integer(row.at("slot"),8)==key.second,
            "Saved footsteps must follow the frozen rig and slot order.");
        const auto& profile=footstep_profiles.at(key);
        const auto& routes=row.at("routes");
        require(routes.is_array() && routes.size()<=profile.by_surface.size()+(profile.fallback ? 1u : 0u),
            "Saved footstep routes exceed frozen profile.");
        std::optional<std::string> previous;
        std::uint64_t total=0;
        for(const auto& route:routes) {
            save_fields(route,{"surface","plays","take"});
            const auto name=save_text(route.at("surface"),32,true);
            const auto* definition=footstep_route(profile,name);
            require(definition && (!previous || *previous<name),"Saved footstep route was duplicated, reordered or absent.");
            const auto plays=save_integer(route.at("plays"),tick-total);
            require(plays>0,"Saved selected routes must have played at least once.");
            const auto take=save_integer(route.at("take"),definition->emitters.size()-1);
            state.selections.emplace(name,RuntimeFootstepSelection{plays,static_cast<std::size_t>(take)});
            previous=name;total+=plays;
        }
        const auto& event_row=row.at("last_acquisition");
        if(event_row.is_null()) {
            require(!total && (!state.release_enabled || row.at("last_release").is_null()),
                "Saved footsteps require an event after a route plays.");
            continue;
        }
        save_fields(event_row,{"tick","support","surface","position_m","reason","gain","emitter","voice"});
        auto& event=state.last_acquisition.emplace();
        event.tick=save_integer(event_row.at("tick"),tick);
        require(event.tick>0 && total<=event.tick,"Saved footstep acquisition chronology is invalid.");
        event.support=save_text(event_row.at("support"));
        event.surface=save_text(event_row.at("surface"),32,true);
        require(event.surface.empty() || valid_collision_surface(event.surface),"Invalid saved footstep surface.");
        if(const auto support=topology->definitions.find(event.support);support!=topology->definitions.end()) {
            const auto* body=registry.try_get<Body>(find(event.support));
            require(body && (body->motion==BodyMotion::Static || body->motion==BodyMotion::Kinematic) &&
                footstep_surface(support->second)==event.surface,"Saved footstep support or collision surface differs.");
        } else {
            require(event.support.size()==32 && event.support.find_first_not_of("0123456789abcdef")==std::string::npos &&
                entity_ids && entity_ids->allocated(gameplay_id(event.support)),
                "Saved footstep support is outside the known entity lineage.");
        }
        event.position=save_vector<3>(event_row.at("position_m"),1e6);
        event.reason=save_text(event_row.at("reason"),32);
        event.gain=static_cast<float>(save_number(event_row.at("gain"),4));
        const auto route_name=profile.by_surface.contains(event.surface) ? event.surface : std::string{};
        const auto* route=footstep_route(profile,route_name);
        if(event.reason=="played") {
            require(route && state.selections.contains(route_name) && event.gain>0 && event.gain<=route->gain,
                "Saved footstep voice does not match the selected route or gain.");
            event.emitter=save_text(event_row.at("emitter"));
            require(*event.emitter==route->emitters.at(state.selections.at(route_name).take),
                "Saved footstep emitter differs from the selected take.");
            event.voice=save_integer(event_row.at("voice"),sounds.next_id()-1);
            require(*event.voice>0,"Saved footstep voice ID cannot be zero.");
            const auto voice=std::ranges::find(sounds.voices(),*event.voice,&SoundVoice::id);
            require(voice==sounds.voices().end() || (voice->emitter==*event.emitter && voice->start_tick==event.tick &&
                voice->gain==event.gain),"Saved footstep receipt differs from its retained sound voice.");
        } else {
            require((event.reason=="unmapped_surface" ? !route :
                route && (event.reason=="weight_below_threshold" || event.reason=="voice_budget")) &&
                event.gain==0 && event_row.at("emitter").is_null() && event_row.at("voice").is_null(),
                "Saved suppressed footstep has an invalid reason or voice.");
        }
        if(state.release_enabled && !row.at("last_release").is_null()) {
            const auto& release_row=row.at("last_release");
            save_fields(release_row,{"cue","acquired_tick","upward_speed_m_s"});
            const auto& cue_row=release_row.at("cue");
            save_fields(cue_row,{"tick","support","surface","position_m","reason","gain","emitter","voice"});
            auto& release=state.last_release.emplace();
            auto& cue=release.cue;
            release.acquired_tick=save_integer(release_row.at("acquired_tick"),event.tick);
            release.upward_speed_m_s=save_number(release_row.at("upward_speed_m_s"),max_foot_release_speed_m_s);
            cue.tick=save_integer(cue_row.at("tick"),tick);
            require(release.acquired_tick>0 && cue.tick>release.acquired_tick,"Saved foot release chronology is invalid.");
            cue.support=save_text(cue_row.at("support"),32);
            cue.surface=save_text(cue_row.at("surface"),32,true);
            require(cue.surface.empty() || valid_collision_surface(cue.surface),"Invalid saved foot release surface.");
            if(release.acquired_tick==event.tick)
                require(cue.support==event.support && cue.surface==event.surface,"Saved foot release differs from its plant.");
            if(const auto support=topology->definitions.find(cue.support);support!=topology->definitions.end()) {
                require(rigid_contact_support_frame(cue.support) && footstep_surface(support->second)==cue.surface,
                    "Saved foot release support or surface differs.");
            } else {
                require(cue.support.size()==32 && cue.support.find_first_not_of("0123456789abcdef")==std::string::npos &&
                    entity_ids && entity_ids->allocated(gameplay_id(cue.support)),"Saved foot release has no support lineage.");
            }
            cue.position=save_vector<3>(cue_row.at("position_m"),1e6);
            cue.reason=save_text(cue_row.at("reason"),32);
            cue.gain=static_cast<float>(save_number(cue_row.at("gain"),1));
            const auto& definition=*profile.release;
            const auto* route=foot_release_cue(definition,cue.surface);
            const bool rising=release.upward_speed_m_s>=definition.min_upward_speed_m_s;
            if(cue.reason=="played") {
                require(route && rising && cue.gain==route->gain,"Saved foot release voice differs from its cue.");
                cue.emitter=save_text(cue_row.at("emitter"));
                cue.voice=save_integer(cue_row.at("voice"),sounds.next_id()-1);
                require(*cue.emitter==route->emitter && *cue.voice>0,"Saved foot release voice identity is invalid.");
                const auto voice=std::ranges::find(sounds.voices(),*cue.voice,&SoundVoice::id);
                require(voice==sounds.voices().end() || (voice->emitter==*cue.emitter && voice->start_tick==cue.tick &&
                    voice->gain==cue.gain),"Saved foot release differs from its retained sound voice.");
            } else {
                require((route ? cue.reason==(rising ? "voice_budget" : "speed_below_threshold") :
                                 cue.reason=="unmapped_surface") &&
                    cue.gain==0 && cue_row.at("emitter").is_null() && cue_row.at("voice").is_null(),
                    "Saved suppressed foot release has an invalid reason or voice.");
            }
        }
    }
}
