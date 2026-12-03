// SPDX-License-Identifier: Apache-2.0
    std::optional<WeatherWindSample> weather_wind_live;
    std::optional<HorizontalWind> staged_weather_wind;

    void commit_weather_wind(const std::optional<HorizontalWind>& caller) {
        require(!caller || !staged_weather_wind, "Caller and gameplay cannot both set weather wind in one tick.");
        if (caller) weather_wind_live=WeatherWindSample{*caller,tick};
        if (staged_weather_wind) weather_wind_live=WeatherWindSample{*staged_weather_wind,tick};
        staged_weather_wind.reset();
    }

    static int32_t POIMA_CALL stage_weather_wind(void* context,double x_m_s,double z_m_s,PoimaGameError* error) {
        return callback(error,[&] {
            require(context,"Weather wind context is absent.");
            auto& self=*static_cast<Impl*>(context);
            self.require_tick();
            const HorizontalWind sample{x_m_s,z_m_s};
            require(valid_weather_wind(sample),"Weather wind needs finite XZ axes in [-100,100] m/s.");
            require(!self.staged_weather_wind,"Gameplay can set weather wind once per tick.");
            self.staged_weather_wind=sample;
        });
    }
