// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
namespace poima { struct TextureImage; }
namespace poima::ui {
enum class ValidationKind { unknown,null_value,boolean,integer,number,string,array,object };
enum class ValidationReason { invalid_value,type_mismatch,missing_field,unknown_field,out_of_range,invalid_hierarchy };
const char* validation_kind_name(ValidationKind) noexcept;
const char* validation_reason_name(ValidationReason) noexcept;
struct ValidationDiagnostic {
    std::optional<std::string> element_id;
    // RFC 6901 pointer relative to the UI ID map. Empty means unknown context.
    // Only valid IDs, known schema fields and fixed array indices are included.
    std::string path;
    ValidationReason reason=ValidationReason::invalid_value;
    ValidationKind expected=ValidationKind::unknown,actual=ValidationKind::unknown;
};
class ValidationError final:public std::runtime_error {
    ValidationDiagnostic diagnostic_;
public:
    ValidationError(const std::string& message,ValidationDiagnostic);
    const ValidationDiagnostic& diagnostic() const noexcept {return diagnostic_;}
};
enum class Kind { panel,label,button };
enum class LengthUnit { dp,percent };
struct Length { double value=0;LengthUnit unit=LengthUnit::dp; };
enum class Position { flow,absolute };
enum class Direction { column,row };
enum class Align { start,center,end,stretch };
enum class Justify { start,center,end,space_between };
enum class HitTest { capture,pass_through };
enum class Overflow { visible,hidden,auto_scroll };
enum class TextAlign { left,center,right };
enum class ImageFit { contain,stretch,nine_slice };
inline constexpr std::size_t max_images=32,max_image_bytes=16u*1024u*1024u;
inline constexpr std::uint32_t max_image_side=4096;
struct Image {
    std::string asset;
    std::optional<ImageFit> fit;
    // Resolved only when freezing a runtime or preparing a virtual viewport.
    // This is owned immutable content, never a serialized part of the style.
    std::shared_ptr<const TextureImage> texture;
    std::optional<std::array<std::uint32_t,4>> slice_insets_px; // top, right, bottom, left
    std::optional<std::string> tint;
};
struct Layout {
    std::optional<Position> position;
    std::optional<Length> width,height,min_width,max_width,min_height,max_height,left,top,right,bottom;
    std::optional<Direction> direction;
    std::optional<Align> align;
    std::optional<Justify> justify;
    std::optional<std::array<double,4>> padding; // top, right, bottom, left; dp
    std::optional<double> gap,grow,shrink;
    std::optional<std::int32_t> order;
    std::optional<HitTest> hit_test;
    std::optional<Overflow> overflow;
};
struct ColorState {
    std::optional<std::string> color,background_color,border_color;
};
struct Style {
    std::optional<std::string> color,background_color,border_color;
    std::optional<double> font_size,border_width,border_radius;
    std::optional<TextAlign> text_align;
    std::optional<ColorState> hover,focus,pressed,disabled;
    std::optional<Image> image;
};
// World-space player foot positions, with inclusive faces.
struct GoalZone {
    std::array<double,3> min{},max{};
    std::optional<std::string> hide_label=std::nullopt;
};
struct UseGoal {
    std::string target;
    double reach=0;
    std::optional<std::string> hide_label=std::nullopt;
};
struct UseGoalHit { std::string target;double distance=0; };
struct Element {
    std::string id,parent,name;Kind kind=Kind::panel;std::string text,action;
    bool visible=true,enabled=true;
    std::optional<Layout> layout=std::nullopt;
    std::optional<Style> style=std::nullopt;
    std::optional<GoalZone> goal=std::nullopt;
    std::optional<UseGoal> use_goal=std::nullopt;
};
// Immutable authored metadata: at most 256 elements, sorted unique nonzero
// lowercase 32-hex IDs. Parents must be panels; maximum depth is 32 (root=1).
// Names are nonempty UTF-8 <=128 bytes. Text is strict UTF-8 without NUL,
// <=16 KiB per element and <=1 MiB total; panels have no text. Only buttons
// have actions: ASCII [A-Za-z0-9_.-], 1..128 bytes. Names/text are not markup.
// Optional layout/style are frozen authoring metadata, not mutable saved state.
// Lengths are finite bounded dp/percent values; dimensions are nonnegative.
// Colors are lowercase #rrggbb or #rrggbbaa; no arbitrary CSS or markup.
using Definition=std::vector<Element>;
Definition parse_definition(const std::string& json);
std::string definition_json(const Definition&);
void validate_definition(const Definition&);
struct Edit { std::string id;std::optional<std::string> text;std::optional<bool> visible,enabled; };
struct Inspection {
    std::string id,text;bool visible=true,enabled=true,effective_visible=true,effective_enabled=true,eligible=false;
    Kind kind=Kind::panel;
};
struct PresentationRow {
    Element element;
    bool effective_visible=true,effective_enabled=true,eligible=false;
};
// Owned, extent-independent projection. No DOM, runtime or GPU pointers.
struct Presentation {
    std::vector<PresentationRow> elements;
    std::string modal;
    std::uint64_t revision=0;
};
// Logical state only: no action execution, input routing or rendering. Button
// eligibility follows ancestor visibility/enabled flags and modal ancestry;
// pixel clipping, focus and hover are presentation state, not authority.
class Model {
    Definition definition_,values_;
    std::vector<std::size_t> goals_,use_goals_;
    std::uint64_t revision_=0;
    std::string modal_;
    mutable std::shared_ptr<const Presentation> presentation_;
public:
    explicit Model(const Definition&);
    const Definition& definition() const noexcept { return definition_; }
    std::uint64_t revision() const noexcept { return revision_; }
    const std::string& modal() const noexcept { return modal_; }
    bool has_pending_goals() const noexcept;
    double pending_use_goal_reach() const noexcept;
    std::vector<Edit> goal_reveals(std::span<const std::array<double,3>> players,
        std::span<const UseGoalHit> hits={}) const;
    std::vector<Inspection> inspect() const;
    std::shared_ptr<const Presentation> presentation() const;
    // Atomic nonempty transaction; no duplicate IDs or empty patches. Accepted
    // edits increment revision once (maximum 2^53-1). Empty definitions reject
    // all edits. nullopt leaves modal unchanged; empty string clears it.
    void edit(std::uint64_t expected,const std::vector<Edit>&,std::optional<std::string> modal=std::nullopt);
    std::string save() const;
    // Strict complete membership/types; restores saved revision and modal.
    // Any validation/allocation failure preserves the previous logical state.
    void load(const std::string&);
};
}
