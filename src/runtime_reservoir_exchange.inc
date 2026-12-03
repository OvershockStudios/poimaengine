// SPDX-License-Identifier: Apache-2.0
    std::uint32_t reservoir_reads=0,reservoir_exchanges=0;

    static std::string_view reservoir_name(const char* bytes,std::uint32_t count) {
        require(bytes && count>=1 && count<=64,"Invalid reservoir name size.");
        const std::string_view name{bytes,count};
        require(valid_input_action_name(name),"Invalid reservoir name.");
        return name;
    }

    static int32_t POIMA_CALL read_reservoir(void* context,const char* name,std::uint32_t name_bytes,
        PoimaGameReservoirContentsV1* result,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);
            self.require_tick();
            require(self.reservoir_reads++<16,"Gameplay reservoir read budget exceeded.");
            require(result && self.water_region && self.water_region->storage(),"Reservoir read needs active water storage and output.");
            const auto contents=self.water_region->storage()->contents(reservoir_name(name,name_bytes));
            *result={contents.volume_m3,contents.capacity_m3};
        });
    }

    static int32_t POIMA_CALL exchange_reservoir(void* context,const char* from,std::uint32_t from_bytes,
        const char* to,std::uint32_t to_bytes,double requested,double* moved,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);
            self.require_tick();
            require(self.reservoir_exchanges++<water::max_reservoir_exchanges,"Gameplay reservoir exchange budget exceeded.");
            require(moved && self.water_region && self.water_region->storage(),"Reservoir exchange needs active water storage and output.");
            // The enclosing fixed-step batch owns the water checkpoint and restores
            // it if gameplay, physics or the hydraulic step rejects the batch.
            *moved=self.water_region->exchange_reservoirs(
                reservoir_name(from,from_bytes),reservoir_name(to,to_bytes),requested);
        });
    }
