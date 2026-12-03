// SPDX-License-Identifier: Apache-2.0
#include "world_schema_ui.hpp"

#include "poima/ui_model.hpp"
#include "ui_authoring_schema.hpp"
#include "world_schema_asset.hpp"
#include <string_view>

namespace poima::world_schema::detail {
void add_ui_schemas(Json& result, const Json& id, const Json& rev, const Json& stable_type,
                    const Json& template_page_limit) {
    auto& methods=result["methods"];
    auto& mutations=methods["world.transact"]["properties"]["ops"]["items"]["oneOf"];
    const auto ui_kind_schema=[&](const char* kind,const Json& text,const Json& action) {
        auto element_schema=object_schema({{"parent",{{"anyOf",Json::array({stable_type,Json{{"type","null"}}})}}},
            {"name",{{"type","string"},{"minLength",1},{"maxLength",128}}},{"kind",{{"const",kind}}},
            {"text",text},{"action",action},{"visible",{{"type","boolean"}}},{"enabled",{{"type","boolean"}}}},
            {"parent","name","kind","text","action","visible","enabled"});
        element_schema["properties"]["layout"]=ui_authoring_schema::layout(std::string_view(kind)=="panel");
        element_schema["properties"]["style"]=ui_authoring_schema::style();
        if(std::string_view(kind)=="label") {
            const auto point=vector(ui_authoring_schema::number(-1e6,1e6),3);
            auto hide_label=stable_type;
            hide_label["description"]="Stable ID of a label without a goal. Hides the label in the same UI revision that reveals this objective.";
            auto zone=object_schema({{"min",point},{"max",point},{"hide_label",hide_label}},{"min","max"});
            zone["description"]="World-space AABB in metres with strictly increasing min/max on each axis. Reveals this label on the first committed tick with a camera-linked player inside.";
            element_schema["properties"]["goal"]=std::move(zone);
            auto use=object_schema({{"target",stable_type},{"reach",ui_authoring_schema::number(.001,10000)},
                {"hide_label",hide_label}},{"target","reach"});
            use["description"]="Reveal this label on a semantic Use edge when the camera's first collider hit is this entity within reach in metres.";
            element_schema["properties"]["use_goal"]=std::move(use);
            element_schema["allOf"].push_back(Json{{"not",{{"required",Json::array({"goal","use_goal"})}}}});
        }
        element_schema.update(ui_authoring_schema::rounded_clip_exclusion());
        return element_schema;
    };
    const Json ui_text={{"type","string"},{"maxLength",16384}},ui_action={{"type","string"},{"pattern","^[A-Za-z0-9_.-]{1,128}$"}};
    const Json ui_element={{"description","Choose exactly one kind: panels require empty text and null action; labels require null action; buttons require a nonempty action token."},
        {"oneOf",Json::array({ui_kind_schema("panel",Json{{"type","string"},{"const",""}},Json{{"type","null"}}),
            ui_kind_schema("label",ui_text,Json{{"type","null"}}),ui_kind_schema("button",ui_text,ui_action)})}};
    mutations.push_back(object_schema({{"op",{{"const","ui.element.set"}}},{"id",stable_type},{"element",ui_element}},{"op","id","element"}));
    mutations.push_back(object_schema({{"op",{{"const","ui.element.remove"}}},{"id",stable_type}},{"op","id"}));
    methods["world.ui.get"]=object_schema({{"id",stable_type},{"revision",rev}},{"id"});
    methods["world.ui.list"]=object_schema({{"revision",rev},{"after",stable_type},{"limit",template_page_limit}});
    methods["runtime.capture"]["properties"]["ui_scale"]={{"type","number"},{"minimum",.25},{"maximum",8},
        {"description","Optional density for a frozen native UI capture; omission retains window display density. Match world.ui.layout scale for geometry comparisons."}};
    methods["world.ui.layout"]=object_schema({{"revision",rev},{"width",{{"type","integer"},{"minimum",1},{"maximum",8192}}},
        {"height",{{"type","integer"},{"minimum",1},{"maximum",8192}}},{"scale",{{"type","number"},{"minimum",.25},{"maximum",8},{"default",1}}}},
        {"revision","width","height"});
    methods["runtime.ui.inspect"]={{"anyOf",Json::array({
        object_schema({{"session_id",id},{"tick",rev},{"ui_revision",rev},{"after",stable_type},{"limit",template_page_limit}},
            {"session_id","tick"}),
        object_schema({{"session_id",id},{"tick",rev},{"ui_revision",rev},{"id",stable_type}},
            {"session_id","tick","id"})})},
        {"description","Read committed logical UI at the exact tick and optional UI revision. Select one stable element id or page in id order. The id selector returns exactly one element and a null next_after. Missing id returns -32004. Combining id with after or limit returns -32602."}};
    const auto ui_edit=object_schema({{"id",stable_type},{"text",{{"type","string"},{"maxLength",16384}}},
        {"visible",{{"type","boolean"}}},{"enabled",{{"type","boolean"}}}},{"id"});
    methods["runtime.ui.edit"]=object_schema({{"session_id",id},{"request_id",id},{"expected_tick",rev},{"expected_ui_revision",rev},
        {"edits",{{"type","array"},{"maxItems",256},{"items",ui_edit}}},{"modal",{{"anyOf",Json::array({stable_type,Json{{"type","null"}}})}}}},
        {"session_id","request_id","expected_tick","expected_ui_revision","edits"});
    methods["save.write"]["properties"]["expected_ui_revision"]=rev;
    methods["save.load"]["properties"]["expected_ui_revision"]={{"anyOf",Json::array({rev,Json{{"type","null"}}})}};
    methods["runtime.ui.activate"]=object_schema({{"session_id",id},{"request_id",id},{"expected_tick",rev},{"expected_ui_revision",rev},
        {"expected_control_sequence",rev},{"expected_gameplay_revision",rev},{"expected_structure_revision",rev},{"id",stable_type}},
        {"session_id","request_id","expected_tick","expected_ui_revision","expected_control_sequence","expected_gameplay_revision","id"});
    methods["save.write"]["properties"]["expected_control_sequence"]=rev;
    methods["save.load"]["properties"]["expected_control_sequence"]={{"anyOf",Json::array({rev,Json{{"type","null"}}})}};
    result["ui"]={{"presentation_available",static_cast<bool>(POIMA_GAME_UI)},{"authored_version",4},{"max_elements",256},{"max_depth",32},{"element",ui_element},
        {"max_text_bytes",16384},{"max_total_text_bytes",1048576},
        {"images",{{"max_unique",ui::max_images},{"max_base_level_bytes",ui::max_image_bytes},
            {"scope","Immutable standalone sRGB image packages loaded with runtime content. The image paints behind the element contents without changing layout or hit-testing."}}},
        {"state","Same-tick native text/visibility/enabled/modal edits with independent ui_revision and retry receipts. Runtime inspection pagination requires ui_revision after the first page."},
        {"save_guard","save.write/load require expected_ui_revision and expected_control_sequence for an active UI-bearing world; stopped restore accepts absent or null. Snapshot v5 preserves logical UI state and control sequence; v4 restores sequence zero."},
        {"limits","Button actions invoke compiled Control callbacks without advancing simulation. C# UI writes are staged atomically; Optional typed layout/style metadata is frozen at runtime start; absent metadata retains the default layout. world.ui.layout observes an ephemeral virtual viewport, not live focus/scroll or physical input."},
        {"authority","Stable native panel/label/button definitions; frozen at runtime start. Parent must be a panel; panel text is empty; only buttons have non-null action tokens. RmlUi is presentation, not authored authority."}};
}

}
