// SPDX-License-Identifier: Apache-2.0
// Included inside Runtime::Impl. Gameplay reads committed UI; commands publish
// once after a successful callback, never through the presentation document.
    void clear_ui_commands() noexcept {
        ui_commands.clear();ui_modal.reset();ui_calls=ui_text_bytes=0;
    }
    std::optional<RuntimeRayHit> use_goal_hit(const RuntimeInput& input,double reach) const {
        const auto actor=topology->identities.find(input.entity);
        if(actor==topology->identities.end())return {};
        const auto& controller=registry.get<Controller>(actor->second);
        if(controller.settings.camera.empty() || controller.character->IsSuppressed())return {};
        const auto& view=registry.get<Node>(find(controller.settings.camera)).world;
        RuntimeRay query{{view[12],view[13],view[14]},{-view[8],-view[9],-view[10]},reach,{input.entity}};
        // Truncate rays at the native query boundary. A short Use edge near the
        // boundary can still reach a nearer target and must never fail the step.
        const double length=std::hypot(query.direction[0],query.direction[1],query.direction[2]);
        if(!std::isfinite(length) || length<1e-12)return {};
        for(auto& axis:query.direction)axis/=length;
        for(std::size_t i=0;i<3;++i) {
            if(std::abs(query.origin[i])>1e6)return {};
            const auto direction=query.direction[i];
            if(direction!=0) {
                const auto boundary=std::copysign(1e6,direction);
                const auto limit=(boundary-query.origin[i])/direction;
                if(limit<=query.distance)query.distance=std::nextafter(limit,0.);
            }
        }
        if(query.distance<.001)return {};
        return physics_raycast(query);
    }
    void reveal_ui_goals(std::span<const RuntimeInput> edges) {
        const bool zones=ui_model->has_pending_goals();
        const auto reach=edges.empty() ? 0. : ui_model->pending_use_goal_reach();
        if(!zones && reach==0)return;
        std::vector<std::array<double,3>> players;
        if(zones)for(const auto entity:topology->characters) {
            const auto& controller=registry.get<Controller>(entity);
            if(controller.settings.camera.empty() || controller.character->IsSuppressed())continue;
            const auto position=controller.character->GetPosition();
            players.push_back({position.GetX(),position.GetY(),position.GetZ()});
        }
        std::vector<ui::UseGoalHit> hits;
        if(reach>0)for(const auto& input:edges)if(input.use) {
            const auto hit=use_goal_hit(input,reach);
            if(hit)hits.push_back({hit->entity,hit->distance});
        }
        const auto reveals=ui_model->goal_reveals(players,hits);
        if(reveals.empty())return;
        auto next=std::make_shared<ui::Model>(*ui_model);
        next->edit(ui_model->revision(),reveals);
        ui_model.swap(next);
    }
    void require_tick() const { require(game_phase==GamePhase::tick,"This service is available only during Tick."); }
    void require_callback() const { require(game_phase!=GamePhase::idle,"This service requires a gameplay callback."); }
    const ui::Element& ui_definition(const std::string& id) const {
        const auto& values=ui_model->definition();
        const auto found=std::lower_bound(values.begin(),values.end(),id,[](const auto& e,const auto& key){return e.id<key;});
        require(found!=values.end() && found->id==id,"Unknown UI element.");return *found;
    }
    static std::string ui_id(PoimaUiId id) { return gameplay_id(PoimaEntityId{id.high,id.low}); }
    static int32_t POIMA_CALL get_ui(void* context,const PoimaUiId* id,PoimaGameUiState* output,char* text,uint32_t capacity,uint32_t* required,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);self.require_callback();
            require(id && output && required && capacity<=16384 && (capacity==0 || text),"Invalid UI read pointers/capacity.");
            *output={};*required=0;const auto key=ui_id(*id);self.ui_definition(key);
            const auto state=self.ui_model->presentation();
            const auto row=std::lower_bound(state->elements.begin(),state->elements.end(),key,[](const auto& e,const auto& value){return e.element.id<value;});
            require(row!=state->elements.end() && row->element.id==key,"UI presentation membership differs from authority.");
            const auto& value=row->element;*required=static_cast<uint32_t>(value.text.size());
            *output={self.ui_model->revision(),static_cast<uint32_t>(value.kind),value.visible,value.enabled,
                row->effective_visible,row->effective_enabled,row->eligible,*required,0};
            if(capacity) {require(capacity>=*required,"UI text buffer is too small.");std::memcpy(text,value.text.data(),value.text.size());}
        });
    }
    static int32_t POIMA_CALL edit_ui(void* context,const PoimaGameUiPatch* patches,uint32_t count,const PoimaGameUiModalEdit* modal,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);self.require_callback();
            require(self.ui_calls++<4096,"Gameplay UI call budget exceeded.");
            require(count<=256 && (count==0 || patches) && (count!=0 || (modal && modal->change==1)),"Invalid or empty UI edit.");
            auto next=self.ui_commands;auto next_modal=self.ui_modal;std::set<std::string> seen;std::size_t bytes=0;
            for(uint32_t i=0;i<count;++i) {
                const auto& p=patches[i];const auto id=ui_id(p.id);self.ui_definition(id);
                require(seen.insert(id).second && p.mask>=1 && p.mask<=7 && p.visible<=1 && p.enabled<=1,"Invalid UI patch identity/mask/flags.");
                require((p.mask&1) ? (p.text_bytes<=16384 && (p.text_bytes==0 || p.text)) : (!p.text && p.text_bytes==0),"Invalid UI text encoding.");
                require((p.mask&2) || p.visible==0,"Unused UI visibility must be zero.");
                require((p.mask&4) || p.enabled==0,"Unused UI enabled flag must be zero.");
                auto& edit=next[id];edit.id=id;
                if(p.mask&1) {bytes+=p.text_bytes;edit.text=std::string(p.text ? p.text : "",p.text_bytes);}
                if(p.mask&2)edit.visible=p.visible!=0;
                if(p.mask&4)edit.enabled=p.enabled!=0;
            }
            require(bytes<=1024*1024-self.ui_text_bytes,"Gameplay UI text command budget exceeded.");
            if(modal) {
                require(modal->reserved==0 && modal->change<=1,"Invalid UI modal encoding.");
                if(modal->change) {
                    next_modal=(modal->id.high || modal->id.low) ? ui_id(modal->id) : std::string{};
                    if(!next_modal->empty())require(self.ui_definition(*next_modal).kind==ui::Kind::panel,"UI modal must name a panel.");
                }else require(modal->id.high==0 && modal->id.low==0,"Unchanged modal must have a zero ID.");
            }
            // Validate values and budgets immediately, but defer modal visibility
            // until the callback ends (hide + clear can be separate calls).
            ui::Definition validation;const auto current=self.ui_model->presentation();validation.reserve(current->elements.size());
            for(const auto& row:current->elements) {
                auto value=row.element;
                if(const auto found=next.find(value.id);found!=next.end()) {
                    const auto& edit=found->second;if(edit.text)value.text=*edit.text;if(edit.visible)value.visible=*edit.visible;if(edit.enabled)value.enabled=*edit.enabled;
                }
                validation.push_back(std::move(value));
            }
            ui::validate_definition(validation);
            self.ui_commands.swap(next);self.ui_modal.swap(next_modal);self.ui_text_bytes+=bytes;
        });
    }
    static int32_t POIMA_CALL get_control(void* context,PoimaGameUiControlEvent* output,PoimaGameError* error) {
        return callback(error,[&] {auto& self=*static_cast<Impl*>(context);require(output && self.game_phase==GamePhase::control,"No active Control event.");*output=self.control_event;});
    }
    static int32_t POIMA_CALL request_control(void* context,uint32_t intent,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);require(self.game_phase==GamePhase::control && (intent==1 || intent==2),"Invalid control phase/intent.");
            const auto next=static_cast<RuntimeControlIntent>(intent);
            require(self.control_intent==RuntimeControlIntent::none || self.control_intent==next,"Conflicting playback intents in one Control callback.");self.control_intent=next;
        });
    }
    PoimaGameWaterSampleServicesV1 services() {
        PoimaGameWaterSampleServicesV1 environment{};
        auto& api=environment.wind.reservoir;
        auto& wetness=api.solar.wetness;
        auto& textured=wetness.timed.textured;
        auto& directional=textured.directional;
        auto& marks=directional.marks;
        auto& particles=marks.particles;auto& attachments=particles.attachments;auto& recovery=attachments.recovery;auto& full=recovery.animation;auto& drive=full.drive;auto& physical=drive.physical;auto& capsule=physical.capsule;auto& camera_pose=capsule.camera_pose;auto& rate=camera_pose.animation_rate;auto& grounding=rate.grounding;auto& orientation=grounding.orientation;auto& extended=orientation.character_stance;auto& result=extended.camera_lens;
        result.root_motion.ik.regions.actions.preferences.instances.navigation={{{{{7,sizeof(environment),this,&get_entity,&cast_ray,&move_body,&sound_event,&get_animation,&set_animation,
            &save_info,&save_request,&save_result,&component_query,&component_get,&component_set,&entity_alive,
            &spawn_entity,&despawn_entity,&template_component_get,&get_ui,&edit_ui,&get_control,&request_control},
            &get_animation_extended,&set_animation_extended},&get_animation_layer,&set_animation_layer},&set_character_input},&query_navigation};
        result.root_motion.ik.regions.actions.preferences.instances.instance_node=&resolve_instance_node;
        result.root_motion.ik.regions.actions.preferences.preference_snapshot=&get_player_preferences;result.root_motion.ik.regions.actions.preferences.preference_patch=&patch_player_preferences;
        result.root_motion.ik.regions.actions.preferences.preference_result=&get_player_preference_result;result.root_motion.ik.regions.actions.input_action=&get_input_action;
        result.root_motion.ik.regions.hit_test=&hit_test_gameplay;result.root_motion.ik.ik_get=&get_two_bone_ik;result.root_motion.ik.ik_set=&set_two_bone_ik;result.root_motion.root_motion_get=&get_root_motion;result.root_motion.root_motion_set=&set_root_motion;result.camera_lens_get=&get_camera_lens;result.camera_lens_set=&set_camera_lens;extended.character_stance_get=&get_character_stance;extended.character_stance_set=&set_character_stance;orientation.ik_orientation_get=&get_two_bone_ik_orientation;orientation.ik_orientation_set=&set_two_bone_ik_orientation;grounding.grounding_get=&get_grounding_control;grounding.grounding_set=&set_grounding_control;rate.animation_rate_set=&set_animation_rate;camera_pose.camera_pose_get=&get_camera_pose;camera_pose.camera_pose_set=&set_camera_pose;capsule.capsule_cast=&cast_capsule_gameplay;physical.physical_rig_summary=&get_physical_summary;physical.physical_rig_part=&get_physical_part;physical.physical_rig_command=&set_physical_command;drive.physical_rig_summary_v2=&get_physical_summary_v2;drive.physical_rig_drive_get=&get_physical_drive;drive.physical_rig_drive_set=&set_physical_drive;
        full.physical_rig_animation_get=&get_physical_animation;
        full.physical_rig_animation_layer_get=&get_physical_animation_layer;
        full.physical_rig_animation_set=&set_physical_animation;
        full.physical_rig_animation_rate_set=&set_physical_animation_rate;
        full.physical_rig_drive_source_get=&get_physical_drive_source;
        full.physical_rig_drive_source_set=&set_physical_drive_source;
        recovery.physical_recovery_get=&get_physical_recovery;recovery.physical_recovery_request=&request_physical_recovery;
        attachments.attachment_get=&get_game_attachment;attachments.attachment_set=&set_game_attachment;
        particles.particle_burst=&burst_game_particles;
        marks.surface_mark=&stage_surface_mark;
        directional.surface_mark_direction=&stage_directional_surface_mark;
        textured.surface_mark_texture=&stage_textured_surface_mark;
        wetness.timed.surface_mark_timed=&stage_timed_surface_mark;
        wetness.wetness_advance=&stage_gameplay_wetness;
        api.solar.solar_lighting_set=&stage_solar_lighting;
        api.reservoir_contents=&read_reservoir;
        api.reservoir_exchange=&exchange_reservoir;
        environment.wind.weather_wind_set=&stage_weather_wind;
        environment.water_sample=&read_water_sample;
        return environment;
    }
    std::shared_ptr<ui::Model> prepare_ui_commands() const {
        if(ui_commands.empty() && !ui_modal)return {};
        std::vector<ui::Edit> edits;edits.reserve(ui_commands.size());for(const auto& [id,value]:ui_commands) {(void)id;edits.push_back(value);}
        auto candidate=std::make_shared<ui::Model>(*ui_model);candidate->edit(ui_model->revision(),edits,ui_modal);return candidate;
    }
    RuntimeControlResult control(std::uint64_t expected_ui,std::uint64_t expected_sequence,const std::string& id) {
        require(game_phase==GamePhase::idle && (!save_queue.pending() || save_queue.dispatched()),"Resolve pending work before Control.");
        require(!player_preferences_prepared,"Flush pending player preferences before another Control boundary.");
        require(game && expected_ui==ui_model->revision() && expected_sequence==control_sequence,"Control requires a loaded game and current UI/control revisions.");
        require(control_sequence<9007199254740991ULL,"Control sequence exhausted.");
        require(game_revision<9007199254740991ULL,"Gameplay revision limit reached.");
        const auto& definition=ui_definition(id);const auto state=ui_model->inspect();
        const auto found=std::find_if(state.begin(),state.end(),[&](const auto& row){return row.id==id;});
        require(found!=state.end() && found->eligible,"UI action is not logically eligible.");
        const auto save_checkpoint=save_queue;auto game_checkpoint=game->state();
        clear_ui_commands();game_character_inputs.clear();control_intent=RuntimeControlIntent::none;control_event={};
        const auto numeric=gameplay_id(id);control_event.element={numeric.high,numeric.low};control_event.sequence=control_sequence+1;
        control_event.action_bytes=static_cast<uint32_t>(definition.action.size());std::copy(definition.action.begin(),definition.action.end(),control_event.action);
        try {
            game_phase=GamePhase::control;auto api=services();game->control(gameplay_abi::physical_rig_drive_baseline(api.wind.reservoir.solar.wetness.timed.textured.directional.marks.particles.attachments.recovery.animation.drive),tick);game_phase=GamePhase::idle;
            game->validate_entity_references([](void* context,PoimaEntityId entity){return static_cast<RuntimeComponents*>(context)->alive(entity);},components.get());
            auto candidate=prepare_ui_commands();
            validate_player_preferences_boundary();
            require(!save_queue.pending() || save_queue.commit(tick),"Cannot commit Control save intent.");
            if(candidate)ui_model.swap(candidate);
            // Control can change TState at an unchanged tick. Invalidate old
            // gameplay drafts as well as ordered control/save observations.
            ++game_revision;++control_sequence;
            const RuntimeControlResult result{control_sequence,ui_model->revision(),control_intent};
            clear_ui_commands();game_character_inputs.clear();control_event={};control_intent=RuntimeControlIntent::none;return result;
        }catch(...) {
            clear_player_preferences_commands();
            game_phase=GamePhase::idle;save_queue=save_checkpoint;game->state().swap(game_checkpoint);
            clear_ui_commands();game_character_inputs.clear();control_event={};control_intent=RuntimeControlIntent::none;throw;
        }
    }
