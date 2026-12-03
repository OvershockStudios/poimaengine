// SPDX-License-Identifier: Apache-2.0
// Included in World. Reads use the current committed native particle state.
    Json inspect_particles(const Json& params) const {
        fields(params, {"session_id", "tick", "after", "limit"}, {"session_id", "tick"});
        runtime_guard(params);
        const auto tick = runtime_->inspect().tick;
        require(revision(params.at("tick")) == tick, "Runtime tick conflict.", -32009);
        const auto limit = params.contains("limit") ? revision(params.at("limit")) : 32;
        require(limit >= 1 && limit <= 64, "Particle observation page limit must be 1..64.");
        std::uint64_t after = 0;
        if (params.contains("after")) {
            const auto& cursor = params.at("after");
            require(cursor.is_string(), "Particle cursor must be a decimal ID string.");
            const auto& text = cursor.get_ref<const std::string&>();
            require(!text.empty() && text.size() <= 20 && text[0] >= '1' && text[0] <= '9',
                "Particle cursor must be a nonzero decimal ID without leading zeroes.");
            const auto parsed = std::from_chars(text.data(), text.data() + text.size(), after);
            require(parsed.ec == std::errc{} && parsed.ptr == text.data() + text.size(), "Particle cursor is outside the ID range.");
        }
        const auto observed = runtime_->particle_observation();
        const auto counts = [](const particles::Counts& c) {
            Json result={{"live", c.live}, {"spawned", c.spawned}, {"dropped", c.dropped}, {"expired", c.expired}, {"removed", c.removed}};
            if(c.collided)result["collided"]=c.collided;
            return result;
        };
        auto sources = Json::array();
        std::map<particles::EmitterId, const RuntimeParticleSource*> sprite_sources;
        for (const auto& source : observed.sources) {
            sources.push_back({{"id", std::to_string(source.id)}, {"entity", source.entity}, {"draining", source.draining},
                {"position_m", source.status.pose.position_m}, {"rotation", source.status.pose.rotation},
                {"emitting", source.status.emitting}, {"counts", counts(source.status.particles)}});
            if(source.inherit_velocity > 0)
                sources.back()["velocity_inheritance"]={{"factor",source.inherit_velocity},
                    {"authored_velocity_m_s",{{"minimum",source.authored_velocity_m_s.minimum},
                        {"maximum",source.authored_velocity_m_s.maximum}}},
                    {"contribution_m_s",source.status.inherited_velocity_m_s}};
            if(source.ribbon) {
                auto samples=Json::array();
                for(const auto& sample:*source.ribbon)
                    samples.push_back({{"tick",sample.tick},{"position_m",sample.position_m},{"starts_strip",sample.starts_strip}});
                sources.back()["ribbon"]={{"samples",std::move(samples)}};
            }
            if(source.rain) {
                const auto& rain=*source.rain;
                sources.back()["rain"]={{"phase",rain.phase},{"scheduled_births",rain.scheduled_births},
                    {"blocker",rain.blocker ? Json(*rain.blocker) : Json(nullptr)}};
            }
            if (source.water_flow) {
                const auto& [profile,sample]=*source.water_flow;
                const auto direction=profile.direction==WaterFlowDirection::Both ? "both" :
                    profile.direction==WaterFlowDirection::Reverse ? "reverse" : "forward";
                sources.back()["water_flow"]={{"port",profile.port},{"direction",direction},
                    {"tick",sample.tick},{"volume_microlitres",sample.volume_microlitres},
                    {"phase_microlitres",sample.phase_microlitres},{"scheduled_births",sample.scheduled_births}};
            }
            if(source.expire_on_contact) {
                auto& trace=sources.back()["surface_collision"];
                trace={{"mode","expire"},{"last_step",nullptr}};
                if(source.water_contact)trace["water_contact"]=true;
                if(const auto& step=source.contacts) {
                    Json first=nullptr;
                    if(const auto& contact=step->first) {
                        first={{"particle",std::to_string(contact->particle)},
                            {"receiver",contact->receiver.empty() ? Json(nullptr) : Json(contact->receiver)},
                            {"position_m",contact->position_m},
                            {"normal",contact->normal ? Json(*contact->normal) : Json(nullptr)},
                            {"triangle",contact->triangle ? Json(*contact->triangle) : Json(nullptr)}};
                        if(!contact->surface.empty())first["surface"]=contact->surface;
                        if(source.impact_burst && !source.impact_burst->by_surface.empty())
                            first["impact_emitter"]=contact->impact_emitter.empty() ? Json(nullptr) : Json(contact->impact_emitter);
                    }
                    trace["last_step"]={{"tick",step->tick},{"tested",step->tested},{"skipped",step->skipped},
                        {"hits",step->hits},{"first",std::move(first)}};
                }
            }
            if(const auto& profile=source.impact_burst) {
                Json requests=nullptr;
                if(source.contacts)requests=source.contacts->impact_requested;
                auto& value=sources.back()["impact_burst"];
                value={{"requested_last_step",std::move(requests)}};
                if(const auto& burst=profile->fallback) {value["emitter"]=burst->emitter;value["count"]=burst->count;}
                if(!profile->by_surface.empty()) {
                    auto& routes=value["by_surface"]=Json::object();
                    for(const auto& [surface,burst]:profile->by_surface)
                        routes[surface]=burst ? Json{{"emitter",burst->emitter},{"count",burst->count}} : Json(nullptr);
                }
            }
            if(source.impact_mark) {
                auto& value=sources.back()["impact_mark"];
                value={{"last_step",nullptr}};
                if(source.contacts && source.contacts->marks) {
                    constexpr std::array names{"placed","unmapped","unsupported_receiver","command_budget","capacity"};
                    const auto& step=*source.contacts->marks;
                    Json outcomes=Json::object();
                    for(std::size_t i=0;i<names.size();++i)outcomes[names[i]]=step.counts[i];
                    Json first=nullptr;
                    if(const auto& receipt=step.first) {
                        const auto& contact=receipt->contact;
                        first={{"particle",std::to_string(contact.particle)},
                            {"receiver",contact.receiver.empty() ? Json(nullptr) : Json(contact.receiver)},
                            {"position_m",contact.position_m},
                            {"normal",contact.normal ? Json(*contact.normal) : Json(nullptr)},
                            {"triangle",contact.triangle ? Json(*contact.triangle) : Json(nullptr)},
                            {"surface",contact.surface.empty() ? Json(nullptr) : Json(contact.surface)},
                            {"outcome",names[static_cast<std::size_t>(receipt->outcome)]},
                            {"mark_id",receipt->mark_id ? Json(std::to_string(receipt->mark_id)) : Json(nullptr)}};
                    }
                    value["last_step"]={{"tick",source.contacts->tick},{"counts",std::move(outcomes)},{"first",std::move(first)}};
                }
            }
            if (source.sprite) sprite_sources.emplace(source.id, &source);
        }
        auto instances = Json::array();
        Json next = nullptr;
        std::uint64_t last = 0;
        for (const auto& instance : observed.instances) {
            if (instance.id <= after) continue;
            if (instances.size() == limit) { next = std::to_string(last);break; }
            instances.push_back({{"id", std::to_string(instance.id)}, {"emitter", std::to_string(instance.emitter)},
                {"position_m", instance.position_m}, {"velocity_m_s", instance.velocity_m_s}, {"age_ticks", instance.age_ticks},
                {"lifetime_ticks", instance.lifetime_ticks}, {"size_m", instance.size_m}, {"linear_rgba", instance.linear_rgba}});
            if (const auto found = sprite_sources.find(instance.emitter); found != sprite_sources.end()) {
                const auto& source = *found->second;
                const auto sample = particles::sample_sprite(instance, *source.sprite, source.sprite_texture->mips.front());
                instances.back()["presentation"] = {{"texture", source.sprite->texture_sha256}, {"size_m", sample.size_m},
                    {"opacity", sample.opacity}, {"texel_rect", sample.texel_rect},
                    {"frame", sample.frame ? Json(*sample.frame) : Json(nullptr)}, {"visible", sample.visible()}};
                if(!source.sprite->tint_over_life.empty())
                    instances.back()["presentation"]["linear_rgb"] = sample.linear_rgb;
                if(!source.draining && !source.sprite->spotlight_entity.empty())
                    instances.back()["presentation"]["spotlight"] = {{"entity", source.sprite->spotlight_entity},
                        {"gain", source.sprite->spotlight_gain}};
            }
            last = instance.id;
        }
        Json result={{"session_id", runtime_id_}, {"tick", tick}, {"active", observed.active},
            {"counts", counts(observed.status.particles)}, {"sources", std::move(sources)},
            {"particles", std::move(instances)}, {"next_after", std::move(next)}};
        if(observed.rain) {
            const auto& rain=*observed.rain;
            result["rain"]={{"rain_nm",rain.rain_nm ? Json(*rain.rain_nm) : Json(nullptr)},
                {"ticks_remaining",rain.ticks_remaining},
                {"sample_tick",rain.sample_tick ? Json(*rain.sample_tick) : Json(nullptr)}};
        }
        return result;
    }
