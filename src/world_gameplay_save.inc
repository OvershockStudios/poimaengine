// SPDX-License-Identifier: Apache-2.0
// Owner-only post-batch coordination. Gameplay callbacks never enter this code.
    static GameplaySaveEpoch save_epoch(const std::string& id) {
        const auto value=gameplay_id(id);return {value.high,value.low};
    }
    static std::string epoch_text(GameplaySaveEpoch epoch) { return gameplay_id(PoimaEntityId{epoch.high,epoch.low}); }
    void configure_runtime_saves(Runtime& runtime) {
        runtime.gameplay_save_host(save_epoch(new_id()),&gameplay_save_ledger_);
        runtime.gameplay_player_preferences_host(gameplay_player_preferences_);
        require(runtime.gameplay_saves().configure(!save_root_.empty(),save_configuration_generation_),"Cannot configure gameplay save host.");
    }
    static Json gameplay_save_json(const GameplaySaveResult& result) {
        const auto& r=result.request;const auto& c=result.completion;
        return {{"epoch",epoch_text(r.ticket.epoch)},{"sequence",r.ticket.sequence},{"kind",static_cast<unsigned>(r.kind)},
            {"state",static_cast<unsigned>(result.state)},{"requested_tick",r.requested_tick},{"committed_tick",r.committed_tick},
            {"generation",c.generation},{"recovered",c.recovered},{"error_code",c.error_code},{"diagnostic",c.diagnostic.data()},
            {"restored_epoch",c.restored_epoch.valid() ? Json(epoch_text(c.restored_epoch)) : Json(nullptr)},{"restored_tick",c.restored_tick}};
    }
    void finish_gameplay_save(const GameplaySaveRequest& request,const GameplaySaveCompletion& completion) noexcept {
        const auto published=gameplay_save_ledger_.complete(request,completion);
        // All fields were validated before irreversible effects. A violation is
        // an engine bug; never discard an operation whose outcome is unknown.
        if(published==GameplaySavePublication::recorded || published==GameplaySavePublication::replayed) {
            if(runtime_->gameplay_saves().epoch()==request.ticket.epoch)runtime_->gameplay_saves().clear(request.ticket);
            pending_gameplay_write_.reset();
        } else runtime_->gameplay_saves().mark_resolving(-32070,"Internal save result validation failed; operation retained.");
    }
    void resolve_gameplay_write(const GameplaySaveRequest& request) noexcept {
        if(!pending_gameplay_write_)return;
        GameplaySaveCompletion completion;
        try {
            const auto& pending=*pending_gameplay_write_;
            const auto observed=saves::Store(pending.path).observe_receipt(pending.operation,pending.hash);
            if(observed.receipt) { completion.succeeded=true;completion.generation=observed.receipt->committed.generation; }
            else if(observed.current_generation<=pending.expected_generation ||
                (observed.oldest_retained_generation>0 && pending.expected_generation+1>=observed.oldest_retained_generation)) {
                completion.error_code=pending.error_code;completion.diagnostic=pending.diagnostic;
            } else {
                runtime_->gameplay_saves().mark_resolving(-32070,"Save receipt is outside retained history; publication cannot be determined.");return;
            }
            finish_gameplay_save(request,completion);
        }catch(const std::exception& error) { runtime_->gameplay_saves().mark_resolving(-32070,error.what()); }
        catch(...) { runtime_->gameplay_saves().mark_resolving(-32070,"Save receipt verification failed; operation retained."); }
    }
    // Complete on the owner, even while paused. Workers own storage inputs;
    // polling never inspects manifests or borrows a Runtime on the worker.
    void pump_gameplay_save_writer() noexcept {
        if(!gameplay_save_writer_ || !runtime_)return;
        try {
            if(!gameplay_save_writer_->busy())return;
            const auto* result=gameplay_save_writer_->poll();if(!result)return;
            const auto* pending=runtime_->gameplay_saves().pending();
            if(!pending || pending->ticket!=result->request.ticket)return;
            if(result->state==GameplaySaveState::succeeded || result->state==GameplaySaveState::failed) {
                finish_gameplay_save(result->request,result->completion);
                if(!runtime_->gameplay_saves().pending())gameplay_save_writer_->clear();
            } else if(result->state==GameplaySaveState::resolving) {
                runtime_->gameplay_saves().mark_resolving(result->completion.error_code,result->completion.diagnostic.data());
                const auto now=std::chrono::steady_clock::now();
                if(now>=save_resolution_after_) {
                    save_resolution_after_=now+std::chrono::milliseconds(100);
                    gameplay_save_writer_->submit_resolution();
                }
            }
        }catch(const std::exception& error) {
            if(runtime_->gameplay_saves().pending())runtime_->gameplay_saves().mark_resolving(-32070,error.what());
        }catch(...) {
            if(runtime_->gameplay_saves().pending())runtime_->gameplay_saves().mark_resolving(-32070,"Background save completion is retained.");
        }
    }
    bool service_gameplay_save() noexcept {
        profiling::Scope trace("save.service");
        const auto* pending=runtime_->gameplay_saves().pending();if(!pending || !pending->committed)return false;
        const auto request=*pending;
        if(pending_gameplay_write_) { resolve_gameplay_write(request);return true; }
        if(gameplay_save_writer_ && gameplay_save_writer_->busy()) { pump_gameplay_save_writer();return false; }
        GameplaySaveCompletion completion;
        try {
            require(request.configuration_generation==save_configuration_generation_,"Gameplay save storage configuration changed.",-32009);
            const std::string slot(request.slot.data());const auto location=save_store_path(slot);
            if(background_gameplay_saves_ && request.kind==GameplaySaveKind::save) {
                // Capture exactly once on the owner, after the atomic batch.
                // Inspect/generation selection, hashing and durability run on
                // the background lane against these immutable copied inputs.
                auto attribution=profiling::job_attribution();attribution.tick=static_cast<std::int64_t>(request.committed_tick);
                gameplay_save_writer_->submit({location,request,runtime_content_hash_,runtime_save_bytes(),attribution});
                if(!runtime_->gameplay_saves().mark_dispatched(request.ticket))
                    runtime_->gameplay_saves().mark_resolving(-32070,"Accepted background save could not mark its dispatch boundary.");
                return true;
            }
            saves::Store store(location);
            const auto observed=store.inspect();
            const auto generation=request.has_expected_generation ? request.expected_generation : observed.generation;
            if(request.kind==GameplaySaveKind::save) {
                const auto bytes=runtime_save_bytes();
                const auto identity=epoch_text(request.ticket.epoch)+":"+std::to_string(request.ticket.sequence);
                const auto operation=content_hash(identity).substr(0,32);
                const auto hash=content_hash(Json{{"ticket",identity},{"slot",slot},{"generation",generation},{"tick",request.committed_tick},
                    {"content",runtime_content_hash_}}.dump());
                // Prepare retained identity before entering a possibly published
                // write. Uncertain outcomes are resolved without a new snapshot.
                PendingGameplayWrite retained;retained.path=location;retained.operation=operation;retained.hash=hash;retained.expected_generation=generation;
                retained.error_code=-32070;gameplay_save_diagnostic(retained.diagnostic,"Save write failed before publication.");
                pending_gameplay_write_=std::move(retained);
                try {
                    const auto written=store.write(generation,operation,bytes,false,hash);
                    completion.succeeded=true;completion.generation=written.committed.generation;
                }catch(const std::exception& error) {
                    const auto* storage=dynamic_cast<const saves::Error*>(&error);
                    // This is the request's only Store::write invocation;
                    // retained requests resolve receipts without writing again.
                    if(storage && storage->write_publication==saves::WritePublication::rejected_before_publication) {
                        completion.error_code=-32009;
                        gameplay_save_diagnostic(completion.diagnostic,error.what());
                        finish_gameplay_save(request,completion);return true;
                    }
                    pending_gameplay_write_->error_code=storage && storage->kind==saves::ErrorKind::conflict ? -32009 : -32070;
                    gameplay_save_diagnostic(pending_gameplay_write_->diagnostic,error.what());
                    resolve_gameplay_write(request);return true;
                }
            } else {
                auto load=prepare_runtime_load(slot,generation,request.allow_recovery,new_id(),runtime_gameplay_config_);
                completion.succeeded=true;completion.generation=load.storage.selected->generation;completion.recovered=load.storage.recovered;
                completion.restored_epoch=load.runtime->gameplay_saves().epoch();completion.restored_tick=load.runtime->inspect().tick;
                // Completion is fixed-size and cannot allocate. Publish metadata
                // immediately before the no-throw owner swap, on this one thread.
                const auto published=gameplay_save_ledger_.complete(request,completion);
                if(published!=GameplaySavePublication::recorded)throw Error(-32070,"Cannot publish gameplay load completion.");
                activate_runtime_load(load);return true;
            }
        }catch(const std::exception& error) {
            completion={};const auto* typed=dynamic_cast<const Error*>(&error);const auto* storage=dynamic_cast<const saves::Error*>(&error);
            completion.error_code=typed ? typed->code : storage && storage->kind==saves::ErrorKind::conflict ? -32009 : -32070;
            gameplay_save_diagnostic(completion.diagnostic,error.what());
        }catch(...) { completion={};completion.error_code=-32070;gameplay_save_diagnostic(completion.diagnostic,"Gameplay save operation failed."); }
        // If an unexpected exception escaped after write entry, its publication
        // status still must be resolved before any terminal result is recorded.
        if(pending_gameplay_write_ && !completion.succeeded) { resolve_gameplay_write(request);return true; }
        finish_gameplay_save(request,completion);return true;
    }
    RuntimeAdvance advance_runtime(std::uint32_t ticks,const std::vector<RuntimeInput>& inputs,
        const std::vector<KinematicTarget>& motions={},const std::vector<SoundCommand>& sounds={},const std::vector<AnimationCommand>& animations={},const std::vector<RuntimeIkCommand>& ik={},const std::vector<RuntimeRootMotionCommand>& root_motion={},const std::vector<RuntimeCameraLensCommand>& camera_lenses={},const std::vector<RuntimeCharacterStanceCommand>& character_stances={},const std::vector<RuntimeGroundingCommand>& grounding={},const std::vector<AnimationRateCommand>& animation_rates={},const std::vector<RuntimeCameraPoseCommand>& camera_poses={},const std::vector<PhysicalRigCommand>& physical_rigs={},
        std::span<const RuntimeSurfaceMarkCommand> surface_marks={},const std::optional<RuntimeSnowStamp>& snow_stamp={},
        const std::optional<wetness::Dose>& wetness_dose={},const std::optional<HorizontalWind>& wind={}) {
        require(bool(runtime_),"No runtime is active.",-32030);
        profiling::SessionScope trace_session(runtime_id_);
        profiling::Scope trace_advance("owner.advance",static_cast<std::int64_t>(runtime_->inspect().tick));
        const bool previously_pending=runtime_->gameplay_saves().pending()!=nullptr;
        bool owner_save_work=false;
        std::optional<GameplaySaveResult> previous_operation;
        if(previously_pending) {
            const auto previous_ticket=runtime_->gameplay_saves().pending()->ticket;
            owner_save_work=service_gameplay_save();
            previous_operation=runtime_->gameplay_saves().query(previous_ticket,&gameplay_save_ledger_);require(!runtime_->gameplay_saves().pending() || runtime_->gameplay_saves().dispatched(),"Save publication is unresolved; no simulation tick advanced.",-32070);
        }
        RuntimeAdvance result;result.save_serviced=owner_save_work;result.operation=previous_operation;result.source=save_epoch(runtime_id_);result.current=result.source;
        result.previous_tick=runtime_->inspect().tick;result.committed_tick=result.previous_tick+ticks;result.current_tick=result.committed_tick;result.stepped=ticks;
        result.first_voice=runtime_->sound_state().next_id();
        prepare_gameplay_player_preferences_boundary();
        try { runtime_->step(ticks,inputs,motions,sounds,animations,{},ik,root_motion,camera_lenses,
            character_stances,grounding,animation_rates,camera_poses,physical_rigs,surface_marks,snow_stamp,wetness_dose,wind); }
        catch(const RuntimeAttachmentContactRejected& error) {throw attachment_contact_error(error);}
        catch(const RuntimeAttachmentSurfaceRejected& error) {throw attachment_surface_error(error);}
        catch(const std::runtime_error& error) { throw Error(-32040,error.what()); }
        // Publish only after the complete native batch succeeds, before a
        // queued Load can replace the Runtime that staged the preference.
        flush_gameplay_player_preferences();
        result.next_voice=runtime_->sound_state().next_id();
        if(const auto* queued=runtime_->gameplay_saves().pending()) {
            const auto ticket=queued->ticket;result.save_serviced=service_gameplay_save() || result.save_serviced;
            result.operation=runtime_->gameplay_saves().query(ticket,&gameplay_save_ledger_);
        }
        // Existing session strings are validated UUIDs, so this conversion does
        // not allocate or fail. RuntimeAdvance itself is a fixed-size value.
        const auto current=gameplay_id(runtime_id_);result.current={current.high,current.low};
        result.current_tick=runtime_->inspect().tick;result.replaced=result.current!=result.source;return result;
    }
    static Json advance_json(const RuntimeAdvance& r,bool replayed=false) {
        Json result={{"session_id",epoch_text(r.source)},{"previous_tick",r.previous_tick},{"tick",r.committed_tick},{"stepped",r.stepped},{"replayed",replayed},
            {"sound_events",{{"first_voice",r.first_voice},{"next_voice",r.next_voice}}},{"current_session_id",epoch_text(r.current)},
            {"current_tick",r.current_tick},{"runtime_replaced",r.replaced},{"save_serviced",r.save_serviced}};
        if(r.operation)result["save_operation"]=gameplay_save_json(*r.operation);
        return result;
    }
