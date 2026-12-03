// SPDX-License-Identifier: Apache-2.0
    std::uint32_t water_sample_reads=0;

    static int32_t POIMA_CALL read_water_sample(void* context,const PoimaGameWaterSampleRequestV1* request,
        PoimaGameWaterSampleResultV1* output,PoimaGameError* error) {
        return callback(error,[&] {
            auto& self=*static_cast<Impl*>(context);
            self.require_tick();
            require(self.water_sample_reads<64,"Gameplay water sample budget exceeded.");
            ++self.water_sample_reads;
            require(request && request->version==1 && request->bytes==sizeof(*request) &&
                output && output->version==1 && output->bytes==sizeof(*output),
                "Invalid gameplay water sample request or result header.");
            for(double coordinate:request->point_m)
                require(std::abs(coordinate)<=1e6,"Water sample coordinates must be finite and within one million metres.");

            const auto sample=water::sample_committed_point(self.water_region ? &*self.water_region : nullptr,
                request->point_m[0],request->point_m[1],request->point_m[2]);
            PoimaGameWaterSampleResultV1 result{};result.version=1;result.bytes=sizeof(result);
            if(self.water_region)result.flags|=1;
            if(sample.current) {
                result.flags|=2;
                std::copy(sample.current->begin(),sample.current->end(),result.current_m_s);
            }
            result.kind=static_cast<std::uint32_t>(sample.kind);
            if(sample.kind!=water::PointColumn::none) {
                result.floor_m=sample.floor;
                result.surface_m=sample.surface;
                result.depth_m=sample.depth;
                result.submersion_m=sample.submersion;
                const auto normal=sample.normal.value_or(std::array<double,3>{0,1,0});
                std::copy(normal.begin(),normal.end(),result.normal);
            }
            *output=result;
        });
    }
