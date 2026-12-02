// SPDX-License-Identifier: Apache-2.0
#include "particle_emitter_json.hpp"

#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>

using Json = nlohmann::json;

static void require(bool valid,const char* failure) {
    if(!valid)throw std::runtime_error(failure);
}

int main() {
    try {
        const std::string texture(64,'a'), light(32,'b');
        const Json original={{"spawn_space","local"},{"simulation_space","world"},{"lifetime_ticks",120},
            {"size_m",.3},{"linear_rgb",{.25,.25,.25}},{"sprite",{{"texture",texture},{"opacity",.5}}}};
        const auto previous=poima::parse_particle_emitter(original);
        require(previous.sprite && previous.sprite->spotlight_entity.empty() && previous.sprite->spotlight_gain==0,
            "Omitted spotlight must stay unlit.");
        auto selected=original;
        selected["sprite"]["spotlight"]={{"entity",light},{"gain",.75}};
        const auto opt=poima::parse_particle_emitter(selected);
        require(opt.sprite && opt.sprite->spotlight_entity==light && opt.sprite->spotlight_gain==.75f &&
            opt.config.linear_rgba==previous.config.linear_rgba &&
            opt.config.spawn_space==previous.config.spawn_space &&
            opt.config.simulation_space==previous.config.simulation_space,
            "Spotlight must preserve authored tint, alpha and simulation spaces.");
        for(const auto& bad: {Json{{"entity",light},{"gain",1.01}},Json{{"entity","too-short"},{"gain",1}},
                Json{{"entity",light}}, Json{{"entity",light},{"gain",1},{"other",false}}}) {
            selected["sprite"]["spotlight"]=bad;
            bool rejected=false;
            try{(void)poima::parse_particle_emitter(selected);}
            catch(const std::invalid_argument&){rejected=true;}
            require(rejected,"Malformed spotlight did not reject.");
        }
        const auto properties=poima::particle_emitter_schema().at("properties").at("sprite").at("properties");
        require(properties.contains("spotlight"),"Spotlight binding missing from schema.");
        std::cout<<"Spotlight sprite authoring: omitted, explicit, discoverable, four invalid cases.\n";
    }catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 1;
    }
}
