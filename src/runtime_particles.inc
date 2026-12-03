// SPDX-License-Identifier: Apache-2.0
// A frozen scene owns at most one particle system. Entity identities and
// emitter identities are separate from the system's reusable storage slots.
    struct ParticleBinding {
        std::string entity,template_id,template_node;
        RuntimeParticleEmitter definition;
        bool draining=false;
        RuntimeParticleRainSample rain{};
        std::optional<RuntimeParticleContactSample> contacts{};
        RuntimeParticleWaterFlowSample water_flow{};
        std::vector<RuntimeParticleRibbonSample> ribbon;
        bool rebase_velocity=false;
    };
    struct ParticleRuntime {
        ParticleRuntime()=default;
        ParticleRuntime(const ParticleRuntime& other)
            :system(other.system.clone()),sources(other.sources),next_id(other.next_id),membership(other.membership),
            rain(other.rain) {}
        particles::System system{runtime_particle_limits};
        std::map<particles::EmitterId,ParticleBinding> sources;
        particles::EmitterId next_id=1;
        std::shared_ptr<const Topology> membership;
        std::optional<RuntimeParticleRainWindow> rain;
    };
    std::unique_ptr<ParticleRuntime> particle_runtime;
    particles::SpriteCatalog particle_sprites;
    struct GameParticleBurst {
        std::string emitter;
        std::uint32_t count;
    };
    std::vector<GameParticleBurst> game_particle_bursts;
    std::size_t game_particle_burst_calls=0;

    static int32_t POIMA_CALL burst_game_particles(void* context,const PoimaGameParticleBurstV1* command,
        PoimaGameError* error) {
        return callback(error,[&] {
            require(context,"Particle burst context is absent.");
            auto& self=*static_cast<Impl*>(context);
            self.require_tick();
            require(self.game_particle_burst_calls<max_gameplay_particle_burst_attempts,
                "Gameplay exceeded 32 particle burst requests in one tick.");
            ++self.game_particle_burst_calls;
            require(command && command->version==1 && command->bytes==sizeof(PoimaGameParticleBurstV1) &&
                command->reserved==0 && (command->emitter.high || command->emitter.low) &&
                command->count>=1 && command->count<=particles::max_burst,"Invalid particle burst request.");

            auto id=gameplay_id(command->emitter);
            const auto active=self.topology->definitions.find(id);
            const auto* target=active==self.topology->definitions.end() ? self.pending_entity(id) : &active->second;
            require(target && target->particle_emitter,"Particle burst requires a live or staged ParticleEmitter.");
            require(!target->particle_emitter->rain,"Rain emitters only accept weather-driven emission.");
            require(!target->particle_emitter->ribbon,"Ribbon sources only sample their committed pose.");
            self.game_particle_bursts.push_back({std::move(id),command->count});
        });
    }

    void restore_particles(const RuntimeDefinition&,const nlohmann::json&);
    void restore_precipitation(const nlohmann::json&);
    nlohmann::json archive_precipitation() const;
    static bool definition_has_rain(const RuntimeDefinition& definition) {
        return std::ranges::any_of(definition.entities,[](const auto& entity) {
            return entity.particle_emitter && entity.particle_emitter->rain;
        });
    }
    static bool definition_has_particles(const RuntimeDefinition& definition) {
        const auto has_emitter=[](const auto& entry){return entry.particle_emitter.has_value();};
        return std::any_of(definition.entities.begin(),definition.entities.end(),has_emitter) ||
            std::any_of(definition.templates.begin(),definition.templates.end(),[&](const auto& recipe) {
                return has_emitter(recipe) || std::any_of(recipe.entities.begin(),recipe.entities.end(),has_emitter);
            });
    }
    static particles::Pose particle_pose(const Matrix4& world) {
        require(rigid_transform(world) && pose_frames::axes(world).basis==pose_frames::Basis::regular,
            "Particle emitter requires a rigid, proper world transform.");
        const auto rotation=runtime_quaternion(world);
        return {{world[12],world[13],world[14]},{rotation.GetX(),rotation.GetY(),rotation.GetZ(),rotation.GetW()}};
    }
    std::pair<std::string,std::string> particle_origin(const std::string& entity) const {
        for(const auto& [root,origin]:topology->spawned) {
            (void)root;
            for(const auto& [local,id]:origin.nodes)if(id==entity)return {origin.template_id,local};
        }
        return {};
    }
    void validate_water_flow_emitter(const RuntimeParticleEmitter& definition) const {
        if (const auto& flow=definition.water_flow) {
            require(!definition.rain && definition.config.particles_per_second==0 &&
                flow->microlitres_per_particle>=1 && flow->microlitres_per_particle<=max_microlitres_per_particle &&
                flow->max_particles_per_tick>=1 && flow->max_particles_per_tick<=max_water_flow_particles_per_tick &&
                (flow->direction==WaterFlowDirection::Forward || flow->direction==WaterFlowDirection::Reverse ||
                    flow->direction==WaterFlowDirection::Both),"Invalid water flow particle profile.");
            require(water_region && water_region->storage() && water_region->storage()->transfer_m3(flow->port),
                "Particle water flow needs a named port in the committed storage network.");
        }
    }
    static void validate_ribbon_emitter(const RuntimeParticleEmitter& definition) {
        if (!definition.ribbon) return;
        const auto& ribbon = *definition.ribbon;
        const auto& config = definition.config;
        require(definition.sprite && !definition.sprite->flipbook && definition.sprite->spotlight_entity.empty() &&
            definition.sprite->tint_over_life.empty() &&
            config.spawn_space == particles::Space::World && config.simulation_space == particles::Space::World &&
            config.lifetime_ticks >= 2 && !config.particles_per_second && !config.expire_on_contact &&
            config.wind_response_s_inv == 0 && config.linear_drag_s_inv == 0 && !definition.burst_count &&
            !definition.rain && !definition.water_flow && !definition.water_contact && !definition.impact_burst &&
            ribbon.sample_limit >= 2 && ribbon.sample_limit <= max_ribbon_samples &&
            ribbon.min_spacing_m >= min_ribbon_spacing_m && ribbon.min_spacing_m < ribbon.break_distance_m &&
            ribbon.break_distance_m <= max_ribbon_break_distance_m,
            "Invalid native ribbon emitter definition.");
    }
    static double ribbon_distance(const particles::Vec3& from, const particles::Vec3& to) {
        return std::hypot(from[0]-to[0],from[1]-to[1],from[2]-to[2]);
    }
    void sample_ribbon(ParticleBinding& source, const particles::Vec3& position) const {
        const auto& profile=*source.definition.ribbon;
        auto& samples=source.ribbon;
        std::erase_if(samples,[&](const auto& sample) {
            return tick-sample.tick>=source.definition.config.lifetime_ticks;
        });
        if(!source.draining && source.definition.config.emitting) {
            const double distance=samples.empty() ? 0 : ribbon_distance(samples.back().position_m,position);
            if(samples.empty() || distance>=profile.min_spacing_m) {
                const bool starts_strip=samples.empty() || distance>profile.break_distance_m;
                if(samples.size()==profile.sample_limit)samples.erase(samples.begin());
                samples.push_back({tick,position,starts_strip});
            }
        }
        if(!samples.empty())samples.front().starts_strip=true;
    }
    void rebase_particle_attachment_velocity(const AttachmentGraph* next) {
        if(!particle_runtime)return;
        const auto* previous=attachment_graph.get();
        for(auto& [id,source]:particle_runtime->sources) {
            if(source.draining || source.definition.config.inherit_velocity==0 ||
                !topology->identities.contains(source.entity))continue;
            const auto* node=&registry.get<Node>(find(source.entity));
            while(node) {
                const auto* before=attachment(previous,node->id);
                const auto* after=attachment(next,node->id);
                if(bool(before)!=bool(after) || (before && after &&
                    (before->anchor!=after->anchor || before->offset!=after->offset || before->released!=after->released))) {
                    source.rebase_velocity=true;
                    break;
                }
                const auto& parent=transform_parent(*node,after);
                node=parent.empty() ? nullptr : &registry.get<Node>(find(parent));
            }
        }
    }
    void synchronize_particles(bool advancing=false) {
        if(!particle_runtime)return;
        auto& state=*particle_runtime;
        if(state.membership!=topology) {
            std::set<std::string_view> active;
            for(auto entry=state.sources.begin();entry!=state.sources.end();) {
                auto& source=entry->second;
                if(source.draining) {++entry;continue;}
                if(topology->identities.contains(source.entity)) {
                    active.insert(source.entity);++entry;continue;
                }
                const auto id=entry->first;
                if(!source.ribbon.empty() || (source.definition.config.simulation_space==particles::Space::World &&
                    state.system.emitter_status(id).particles.live)) {
                    state.system.set_emitting(id,false);source.draining=true;++entry;
                } else {
                    state.system.remove_emitter(id);entry=state.sources.erase(entry);
                }
            }
            for(const auto& [id,entity]:topology->definitions)if(entity.particle_emitter && !active.contains(id)) {
                require(state.sources.size()<runtime_particle_limits.emitters,"Runtime particle emitter capacity exceeded, including draining sources.");
                require(state.next_id<9007199254740991ULL,"Runtime particle emitter identity space exhausted.");
                const auto& definition=*entity.particle_emitter;
                require(!definition.water_contact || definition.config.expire_on_contact,
                    "Particle water contact requires surface collision.");
                require(definition.config.inherit_velocity==0 || (!definition.rain && !definition.water_flow && !definition.ribbon),
                    "Particle velocity inheritance needs ordinary billboard births.");
                require(definition.emission_toggle_action.empty() ||
                    (valid_input_action_name(definition.emission_toggle_action) && definition.config.particles_per_second > 0 &&
                    !definition.rain && !definition.water_flow && !definition.ribbon),
                    "Particle emission toggle requires a valid named input action and a positive continuous billboard rate.");
                validate_water_flow_emitter(definition);
                validate_ribbon_emitter(definition);
                require(definition.burst_count<=particles::max_burst && (definition.burst_count ? valid_input_action_name(definition.burst_action) : definition.burst_action.empty()),
                    "Particle emitter requires a valid named action and positive bounded burst count together.");
                if(const auto& profile=definition.impact_mark) {
                    require(definition.config.expire_on_contact && (profile->fallback || !profile->by_surface.empty()) &&
                        profile->by_surface.size()<=max_particle_impact_surfaces,"Invalid particle impact mark profile.");
                    const auto validate=[&](const RuntimeParticleImpactMark& style) {
                        require(surface_mark_validation::style_in_range(style.style) && style.lifetime_ticks>0 &&
                            style.lifetime_ticks<=max_surface_mark_lifetime_ticks,"Invalid particle impact mark style.");
                        if(!style.profile.empty())(void)surface_mark_profile(style.profile);
                    };
                    if(profile->fallback)validate(*profile->fallback);
                    for(const auto& [surface,style]:profile->by_surface) {
                        require(valid_collision_surface(surface),"Invalid particle impact mark surface.");
                        if(style)validate(*style);
                    }
                }
                if(const auto& profile=definition.impact_burst) {
                    require(definition.config.expire_on_contact && valid_particle_impact_profile(*profile),"Invalid particle impact profile.");
                    visit_impact_bursts(*profile,[&](const auto& burst) {
                        const auto target=topology->definitions.find(burst.emitter);
                        require(burst.count>=1 && burst.count<=max_particle_impact_burst && burst.emitter!=id &&
                            target!=topology->definitions.end() && target->second.particle_emitter &&
                            target->second.particle_emitter->config.simulation_space==particles::Space::World &&
                            !target->second.particle_emitter->rain && !target->second.particle_emitter->ribbon, "Impact burst needs another live world emitter and a bounded count.");
                    });
                }
                auto [template_id,template_node]=particle_origin(id);
                state.system.add_emitter(state.next_id,definition.config,particle_pose(registry.get<Node>(find(id)).world));
                state.sources.emplace(state.next_id,ParticleBinding{id,std::move(template_id),std::move(template_node),definition,false});
                ++state.next_id;
            }
            state.membership=topology;
        }
        for(auto& [id,source]:state.sources)if(!source.draining) {
            const auto pose=particle_pose(registry.get<Node>(find(source.entity)).world);
            if(source.definition.ribbon)
                require(std::ranges::all_of(pose.position_m,[](double coordinate) {
                    return std::isfinite(coordinate) && std::abs(coordinate)<=max_ribbon_position_m;
                }),"Ribbon source is outside its world position bounds.");
            if(source.definition.config.inherit_velocity==0 || source.rebase_velocity ||
                (!advancing && state.system.emitter_status(id).pose!=pose))
                state.system.commit_pose(id,pose);
            else if(advancing)state.system.set_pose(id,pose);
            source.rebase_velocity=false;
        }
    }
    void step_precipitation(std::optional<std::uint32_t> rain_nm) {
        auto& state=*particle_runtime;
        if(!state.rain)return;
        auto& window=*state.rain;
        if(rain_nm) {
            window.rain_nm=rain_nm;
            window.ticks_remaining=*rain_nm ? rain_particle_window_ticks : 0;
        }
        if(!window.ticks_remaining)return;
        --window.ticks_remaining;
        window.sample_tick=tick;
        for(auto& [id,source]:state.sources) {
            if(source.draining || !source.definition.rain || !source.definition.config.emitting)continue;
            const auto& profile=*source.definition.rain;
            auto& sample=source.rain;
            // One game-second depth funds a finite window at the simulation rate.
            // Covered ticks spend the same phase without placing deferred births.
            const auto denominator=profile.nm_per_particle*rain_particle_window_ticks;
            const auto numerator=std::min(*window.rain_nm,denominator*profile.max_particles_per_tick);
            const auto phase=sample.phase+numerator;
            sample.phase=phase%denominator;
            sample.scheduled_births=phase/denominator;
            const auto pose=state.system.emitter_status(id).pose;
            sample.blocker=rain_shelter(source.entity,pose.position_m);
            if(!sample.blocker && sample.scheduled_births)state.system.burst(id,sample.scheduled_births);
        }
    }
    static constexpr std::uint64_t microlitres_per_cubic_metre=1'000'000'000;
    static constexpr std::uint64_t max_water_flow_sample=static_cast<std::uint64_t>(
        water::max_storage_rate * water::step_seconds * microlitres_per_cubic_metre + .5);
    std::uint64_t water_flow_volume(const RuntimeParticleWaterFlowProfile& profile) const {
        const auto transfer=water_region->storage()->transfer_m3(profile.port).value();
        const double volume=selected_water_flow(transfer,profile.direction);
        return static_cast<std::uint64_t>(std::floor(volume*microlitres_per_cubic_metre+.5));
    }
    void step_water_flow_particles() {
        auto& state=*particle_runtime;
        for (auto& [id,source] : state.sources) {
            if (source.draining || !source.definition.water_flow || !source.definition.config.emitting) continue;
            const auto& profile=*source.definition.water_flow;
            auto& sample=source.water_flow;
            sample.tick=tick;
            sample.volume_microlitres=water_flow_volume(profile);
            const auto cap=std::uint64_t(profile.microlitres_per_particle)*profile.max_particles_per_tick;
            const auto credit=sample.phase_microlitres+std::min(sample.volume_microlitres,cap);
            sample.phase_microlitres=static_cast<std::uint32_t>(credit%profile.microlitres_per_particle);
            const auto pending=state.system.emitter_status(id).pending_burst;
            sample.scheduled_births=static_cast<std::uint32_t>(std::min<std::uint64_t>(
                credit/profile.microlitres_per_particle,particles::max_burst-pending));
            if (sample.scheduled_births) state.system.burst(id,sample.scheduled_births);
        }
    }
    static particles::Pose particle_impact_pose(const RuntimeRayHit& hit,const particles::Vec3& direction) {
        auto normal=*hit.normal;
        const auto length=std::hypot(normal[0],normal[1],normal[2]);
        require(std::isfinite(length) && length>0,"Particle impact hit has an invalid normal.");
        const auto facing=std::inner_product(normal.begin(),normal.end(),direction.begin(),0.)>0 ? -length : length;
        for(auto& axis:normal)axis/=facing;
        particles::Quaternion rotation{normal[2],0,-normal[0],1+normal[1]};
        const auto magnitude=std::hypot(rotation[0],rotation[2],rotation[3]);
        if(magnitude>0)for(auto& axis:rotation)axis/=magnitude;
        else rotation={1,0,0,0};
        return {hit.position,rotation};
    }
    struct ParticleMarkPlacement {
        ParticleBinding* source=nullptr;
        const RuntimeParticleImpactMark* style=nullptr;
        RuntimeParticleContact contact;
        particles::Vec3 direction;
    };
    using ParticleMarkPlacements=std::array<ParticleMarkPlacement,max_surface_mark_commands>;

    static void finish_particle_mark(RuntimeParticleMarkSample& sample,const RuntimeParticleContact& contact,
        RuntimeParticleMarkOutcome outcome,std::uint64_t mark_id=0) {
        ++sample.counts[static_cast<std::size_t>(outcome)];
        if(sample.first && sample.first->contact.particle==contact.particle) {
            sample.first->outcome=outcome;
            sample.first->mark_id=mark_id;
        }
    }

    void offer_particle_mark(ParticleBinding& source, std::uint64_t particle,const RuntimeRayHit& hit,
        const particles::Vec3& direction,ParticleMarkPlacements& placements,std::size_t& offered) const {
        auto& sample=*source.contacts->marks;
        const auto& profile=*source.definition.impact_mark;
        RuntimeParticleContact contact{particle,hit.entity,hit.position,hit.normal,hit.triangle,hit.surface};
        if(!sample.first)sample.first=RuntimeParticleMarkReceipt{contact,RuntimeParticleMarkOutcome::unmapped};
        const auto route=profile.by_surface.find(hit.surface);
        const auto& style=route==profile.by_surface.end() ? profile.fallback : route->second;
        if(!style) {
            finish_particle_mark(sample,contact,RuntimeParticleMarkOutcome::unmapped);
        } else if(hit.entity.empty() || !hit.normal || surface_mark_receiver(hit.entity,false)==entt::null) {
            finish_particle_mark(sample,contact,RuntimeParticleMarkOutcome::unsupported_receiver);
        } else if(offered==placements.size()) {
            finish_particle_mark(sample,contact,RuntimeParticleMarkOutcome::command_budget);
        } else {
            placements[offered++]={&source,&*style,std::move(contact),direction};
        }
    }

    bool particle_contact(ParticleBinding& source, std::uint64_t particle, const particles::Vec3& from,
        const particles::Vec3& to,std::optional<particles::PlacedBurst>& spawn,ParticleMarkPlacements& placements,std::size_t& offered) const {
        auto& sample=*source.contacts;
        const particles::Vec3 direction{to[0]-from[0],to[1]-from[1],to[2]-from[2]};
        const auto distance=std::hypot(direction[0],direction[1],direction[2]);
        const auto in_bounds=[](const particles::Vec3& point) {
            return std::ranges::all_of(point,[](double axis){return std::isfinite(axis) && std::abs(axis)<=1e6;});
        };
        if(!(distance>=.001 && distance<=10000) || !in_bounds(from) || !in_bounds(to)) {
            ++sample.skipped;
            return false;
        }
        ++sample.tested;
        RuntimeRay query{from,direction,distance,{}};
        if(!source.draining)query.ignore.push_back(source.entity);
        const auto& profile=source.definition.impact_burst;
        const auto& marks=source.definition.impact_mark;
        auto hit=physics_raycast(query,{},true,!sample.first || (profile && !profile->by_surface.empty()) ||
            (!source.draining && marks && !marks->by_surface.empty()));
        if(source.definition.water_contact && water_region) {
            const auto liquid=water_region->surface_entry(from,to);
            if(liquid && (!hit || liquid->fraction*distance+1e-6<hit->distance))
                hit=RuntimeRayHit{"",liquid->fraction,liquid->fraction*distance,liquid->position_m,
                    liquid->normal,std::nullopt,"water"};
        }
        if(!hit)return false;
        ++sample.hits;
        const bool first=!sample.first;
        if(first)sample.first=RuntimeParticleContact{particle,hit->entity,hit->position,hit->normal,hit->triangle,hit->surface};
        if(sample.marks)offer_particle_mark(source,particle,*hit,direction,placements,offered);
        if(profile && !source.draining && hit->normal) {
            const auto route=profile->by_surface.find(hit->surface);
            const auto& selected=route==profile->by_surface.end() ? profile->fallback : route->second;
            if(!selected)return true;
            const auto& burst=*selected;
            const auto target=std::ranges::find_if(particle_runtime->sources,[&](const auto& row) {
                return !row.second.draining && row.second.entity==burst.emitter;
            });
            require(target!=particle_runtime->sources.end(),"Impact burst target was not synchronized.");
            spawn=particles::PlacedBurst{target->first,burst.count,particle_impact_pose(*hit,direction)};
            sample.impact_requested+=burst.count;
            if(first && !profile->by_surface.empty())sample.first->impact_emitter=burst.emitter;
        }
        return true;
    }
    void step_particles(std::span<const std::string_view> pressed,std::optional<std::uint32_t> rain_nm,
        ParticleMarkPlacements& placements,std::size_t& offered) {
        if(!particle_runtime)return;
        profiling::Scope profile("runtime.particles",static_cast<std::int64_t>(tick));
        synchronize_particles(true);
        auto& state=*particle_runtime;
        for (const auto& [id, source] : state.sources) {
            if (source.draining) continue;
            const auto& definition = source.definition;
            if (!definition.emission_toggle_action.empty() &&
                std::binary_search(pressed.begin(), pressed.end(), definition.emission_toggle_action)) {
                state.system.set_emitting(id, !state.system.emitter_status(id).emitting);
            }
            if (definition.burst_count && std::binary_search(pressed.begin(), pressed.end(), definition.burst_action))
                state.system.burst(id, definition.burst_count);
        }
        // Synchronization above includes gameplay spawns and the finalized pose.
        // Both request paths feed the same native per-emitter budget.
        for(const auto& command:game_particle_bursts) {
            const auto found=std::find_if(state.sources.begin(),state.sources.end(),[&](const auto& entry) {
                return !entry.second.draining && entry.second.entity==command.emitter;
            });
            require(found!=state.sources.end(),"Particle burst target did not survive this tick.");
            const auto pending=state.system.emitter_status(found->first).pending_burst;
            require(command.count<=particles::max_burst-pending,"Particle burst exceeds the per-emitter tick budget.");
            state.system.burst(found->first,command.count);
        }
        game_particle_bursts.clear();
        step_precipitation(rain_nm);
        step_water_flow_particles();
        for(auto& [id,source]:state.sources) {
            (void)id;
            if(source.definition.config.expire_on_contact) {
                source.contacts=RuntimeParticleContactSample{.tick=tick,.first=std::nullopt};
                if(source.definition.impact_mark && !source.draining)source.contacts->marks.emplace();
            }
        }
        struct ContactBatch {
            Impl& owner;
            std::optional<particles::PlacedBurst> spawn;
            ParticleMarkPlacements& placements;
            std::size_t& offered;
        } batch{*this,{},placements,offered};
        state.system.step({&batch,[](void* context,particles::EmitterId emitter,std::uint64_t particle,
            const particles::Vec3& from,const particles::Vec3& to) {
            auto& pending=*static_cast<ContactBatch*>(context);
            return pending.owner.particle_contact(pending.owner.particle_runtime->sources.at(emitter),particle,
                from,to,pending.spawn,pending.placements,pending.offered);
        },[](void* context) {
            return std::exchange(static_cast<ContactBatch*>(context)->spawn,std::nullopt);
        }}, weather_wind_live ? weather_wind_live->velocity_m_s : HorizontalWind{});
        for(auto entry=state.sources.begin();entry!=state.sources.end();) {
            const auto status=state.system.emitter_status(entry->first);
            auto& source=entry->second;
            if(source.definition.ribbon)sample_ribbon(source,status.pose.position_m);
            if(source.draining && source.ribbon.empty() && !status.particles.live) {
                state.system.remove_emitter(entry->first);entry=state.sources.erase(entry);
            } else ++entry;
        }
    }
    std::vector<particles::Instance> particle_instances() const {
        const auto& system=particle_runtime->system;
        std::vector<particles::Instance> result(system.status().particles.live);
        system.write_instances(result);
        return result;
    }
    RuntimeParticleObservation observe_particles() const {
        if(!particle_runtime)return {false,{runtime_particle_limits,tick,0,{}},{},{}};
        const auto& state=*particle_runtime;
        RuntimeParticleObservation result{true,state.system.status(),{},particle_instances(),state.rain};
        result.sources.reserve(state.sources.size());
        for(const auto& [id,source]:state.sources) {
            std::shared_ptr<const TextureImage> texture;
            const auto& sprite=source.definition.sprite;
            if(sprite) {
                const auto index=particle_sprites.indices.at({sprite->texture_sha256,sprite->depth_fade_m});
                texture=particle_sprites.styles.at(index).texture;
            }
            result.sources.push_back({id,source.entity,source.draining,state.system.emitter_status(id),sprite,
                std::move(texture),source.definition.rain ? std::optional(source.rain) : std::nullopt,
                source.definition.config.expire_on_contact,source.contacts,
                source.draining ? std::nullopt : source.definition.impact_burst,source.definition.water_contact,
                source.definition.water_flow ? std::optional(RuntimeParticleWaterFlowObservation{
                    *source.definition.water_flow,source.water_flow}) : std::nullopt,
                source.definition.ribbon ? std::optional(source.ribbon) : std::nullopt,
                source.definition.config.inherit_velocity,source.definition.config.velocity_m_s,
                !source.draining && source.definition.impact_mark.has_value()});
        }
        return result;
    }
