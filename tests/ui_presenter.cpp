// SPDX-License-Identifier: Apache-2.0
#include "poima/ui_presenter.hpp"
#include "poima/ui_document.hpp"
#include "poima/assets.hpp"
#include <span>
#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>
namespace poima {std::span<const std::uint8_t> embedded_ui_font();}
namespace {
void check(bool value,const char* why) {if(!value)throw std::runtime_error(why);}
template<class F>void rejects(F f) {bool failed=false;try{f();}catch(const std::exception&){failed=true;}check(failed,"Invalid presentation succeeded.");}
std::string stable_id(char digit) {return std::string(32,digit);}
poima::UiElementInspection control(poima::UiPresenter& p,const std::string& id) {
    const auto rows=p.inspect();const auto at=std::find_if(rows.begin(),rows.end(),[&](const auto& row){return row.id==id;});check(at!=rows.end(),"Authored control absent from layout inspection.");return *at;
}
void rectangle(const std::array<float,4>& actual,std::array<float,4> expected) {for(std::size_t i=0;i<4;++i)check(std::abs(actual[i]-expected[i])<.05f,"Authored responsive rectangle differs from expected geometry.");}
bool color(const poima::UiFrame& frame,std::array<std::uint8_t,4> value) {return std::any_of(frame.vertices.begin(),frame.vertices.end(),[&](const auto& vertex){return vertex.color==value;});}
void fallback_wrapping_tests() {
    using namespace poima;using namespace poima::ui;
    const auto panel=stable_id('1'),id=stable_id('2');
    // Measure the actual font geometry, so a split inside the last word
    // cannot pass merely by producing the same number of lines.
    const auto text_positions=[](const UiFrame& frame) {
        std::vector<std::array<float,2>> points;
        for(const auto& draw:frame.draws) {
            if(draw.texture==ui_white_texture)continue;
            for(std::size_t i=0;i<draw.index_count;i+=3) {
                const auto point=[&](std::size_t index) {
                    const auto& vertex=frame.vertices[frame.indices[draw.first_index+i+index]];
                    return std::array{vertex.x+draw.translation[0],vertex.y+draw.translation[1]};
                };
                const auto a=point(0),b=point(1),c=point(2);
                if((b[0]-a[0])*(c[1]-a[1])!=(b[1]-a[1])*(c[0]-a[0]))
                    points.insert(points.end(),{a,b,c});
            }
        }
        return points;
    };
    for(const auto kind:{Kind::label,Kind::button}) {
        Model model({{panel,"","Panel",Kind::panel},
            {id,panel,"Status",kind,"Last clear åmber",kind==Kind::button?"status":""}});
        UiPresenter presenter;
        const auto automatic=text_positions(*presenter.frame(model.presentation(),320,480));
        check(!automatic.empty(),"Default wrapping fixture drew no text.");
        model.edit(0,{{id,"Last clear\nåmber"}});
        const auto explicit_break=text_positions(*presenter.frame(model.presentation(),320,480));
        check(automatic==explicit_break,"Default wrap split an ordinary word instead of using a word boundary.");

        model.edit(1,{{id,"å"}});
        const auto single_glyph=text_positions(*presenter.frame(model.presentation(),320,480));
        check(!single_glyph.empty(),"UTF-8 fixture drew no glyph.");
        const auto short_bounds=control(presenter,id).bounds;
        std::string token;
        for(int i=0;i<40;++i)token+="å";
        model.edit(2,{{id,token}});
        const auto wrapped=text_positions(*presenter.frame(model.presentation(),320,480));
        check(wrapped.size()==40*single_glyph.size(),"Wrapping lost UTF-8 glyph geometry.");
        const auto long_control=control(presenter,id);
        const auto long_bounds=long_control.bounds;
        check(long_control.text==token && long_bounds[3]-long_bounds[1]>short_bounds[3]-short_bounds[1],
            "An overwide UTF-8 token no longer wraps.");
        if(kind==Kind::button) {
            check(presenter.input({UiInputKind::focus_next}).focused==id,"Wrapped button lost keyboard focus.");
            presenter.input({UiInputKind::accept_down});
            check(presenter.input({UiInputKind::accept_up}).activated==id,"Wrapped button lost keyboard activation.");
        }
    }
}
void authored_layout_tests() {
    using namespace poima;using namespace poima::ui;
    const auto canvas=stable_id('1'),panel=stable_id('2'),title=stable_id('3'),save=stable_id('4'),resume=stable_id('5'),cover=stable_id('6');
    Definition definition{{canvas,"","Canvas",Kind::panel},{panel,canvas,"Menu",Kind::panel},{title,panel,"Title",Kind::label,"Paused"},{save,panel,"Save",Kind::button,"Save","save"},{resume,panel,"Resume",Kind::button,"Resume","resume"},{cover,"","Cover",Kind::panel,"","",false}};
    // Scientific notation is accepted by pinned RmlUi's strtof-based number
    // parser; this finite subnormal authored offset underflows to float zero.
    Layout root;root.position=Position::absolute;root.left=Length{1e-300};root.top=Length{0};root.width=Length{100,LengthUnit::percent};root.height=Length{100,LengthUnit::percent};root.padding=std::array<double,4>{0,0,0,0};root.direction=Direction::column;root.align=Align::center;root.justify=Justify::center;root.hit_test=HitTest::pass_through;definition[0].layout=root;
    Style transparent;transparent.background_color="#00000000";transparent.border_width=0;definition[0].style=transparent;
    Layout menu;menu.width=Length{320};menu.height=Length{200};menu.padding=std::array<double,4>{16,16,16,16};menu.gap=8;menu.shrink=0;menu.align=Align::stretch;definition[1].layout=menu;
    Style menu_style;menu_style.background_color="#241c24";menu_style.border_width=0;menu_style.disabled=ColorState{std::nullopt,"#563412",std::nullopt};definition[1].style=menu_style;
    for(std::size_t i=2;i<=4;++i) {Layout child;child.width=Length{100,LengthUnit::percent};child.height=Length{i==2?32.:40.};child.shrink=0;child.order=i==2?-10:i==3?2:1;definition[i].layout=child;}
    Style button_style;button_style.background_color="#6f243b";button_style.border_width=0;button_style.border_radius=6;button_style.hover=ColorState{std::nullopt,"#89354e",std::nullopt};button_style.focus=button_style.hover;button_style.pressed=ColorState{std::nullopt,"#531a2c",std::nullopt};button_style.disabled=ColorState{std::nullopt,"#403039",std::nullopt};definition[4].style=button_style;
    Layout overlay;overlay.position=Position::absolute;overlay.left=Length{336};overlay.top=Length{226};overlay.width=Length{288};overlay.height=Length{40};overlay.padding=std::array<double,4>{0,0,0,0};definition[5].layout=overlay;definition[5].style=transparent;
    Model model(definition);UiPresenter presenter;rejects([&]{presenter.inspect();});auto frame=presenter.frame(model.presentation(),960,540);
    const auto rows=presenter.inspect();check(rows.size()==3 && rows[0].id==title && rows[1].id==resume && rows[2].id==save,"Inspector traversal did not follow authored sibling order.");
    rectangle(control(presenter,resume).bounds,{336,226,624,266});rectangle(control(presenter,save).bounds,{336,274,624,314});
    check(color(*frame,{111,36,59,255}),"Authored button palette was not rendered.");
    check(!presenter.input({UiInputKind::pointer_down,5,5}).consumed && !presenter.input({UiInputKind::pointer_up,5,5}).consumed,"Pass-through fullviewport canvas swallowed gameplay input.");
    check(presenter.input({UiInputKind::pointer_down,325,175}).consumed,"Capturing menu padding did not own its gesture.");presenter.input({UiInputKind::pointer_up,325,175});
    check(presenter.input({UiInputKind::focus_next}).focused==resume && presenter.input({UiInputKind::focus_next}).focused==save,"Focus order did not match visual authored order.");presenter.reset_input();
    presenter.input({UiInputKind::pointer_move,350,240});check(color(*presenter.frame(model.presentation(),960,540),{137,53,78,255}),"Authored hover color was not presented.");
    presenter.input({UiInputKind::pointer_down,350,240});check(color(*presenter.frame(model.presentation(),960,540),{83,26,44,255}),"Authored pressed color was not presented.");
    model.edit(0,{{title,"Paused 2"}});presenter.frame(model.presentation(),960,540);check(presenter.input({UiInputKind::pointer_up,350,240}).activated==resume,"Unchanged authored target lost a held gesture during HUD update.");
    presenter.input({UiInputKind::pointer_down,350,240});model.edit(1,{{cover,std::nullopt,true}});presenter.frame(model.presentation(),960,540);
    auto blocked=presenter.input({UiInputKind::accept_down});check(blocked.consumed && blocked.focused==resume,"Occluded focus lost keyboard ownership.");blocked=presenter.input({UiInputKind::accept_up});check(blocked.consumed && !blocked.activated,"Fresh keyboard confirm activated a fully covered control.");
    presenter.input({UiInputKind::accept_down});model.edit(2,{{cover,std::nullopt,false}});presenter.frame(model.presentation(),960,540);blocked=presenter.input({UiInputKind::accept_up});check(blocked.consumed && !blocked.activated,"Removing cover rearmed an initially blocked held confirm.");auto release=presenter.input({UiInputKind::pointer_up,350,240});check(release.consumed && !release.activated,"Occlusion change retained an armed callback or lost release ownership.");
    presenter.input({UiInputKind::accept_down});model.edit(3,{{cover,std::nullopt,true}});presenter.frame(model.presentation(),960,540);blocked=presenter.input({UiInputKind::accept_up});check(blocked.consumed && !blocked.activated,"New cover retained a previously armed keyboard confirm.");model.edit(4,{{cover,std::nullopt,false}});presenter.frame(model.presentation(),960,540);
    presenter.input({UiInputKind::pointer_down,350,240});auto altered=std::make_shared<Presentation>(*model.presentation());altered->elements[4].element.action="different";presenter.frame(altered,960,540);check(!presenter.input({UiInputKind::pointer_up,350,240}).activated,"Changed action retained an armed gesture.");
    presenter.reset_input();presenter.frame(model.presentation(),640,360);rectangle(control(presenter,resume).bounds,{176,136,464,176});
    presenter.frame(model.presentation(),1920,1080,2);rectangle(control(presenter,resume).bounds,{672,452,1248,532});
    presenter.frame(model.presentation(),960,540);model.edit(5,{{panel,std::nullopt,std::nullopt,false}});frame=presenter.frame(model.presentation(),960,540);check(!control(presenter,resume).enabled && color(*frame,{86,52,18,255}) && color(*frame,{64,48,57,255}),"Inherited disabled state did not apply authored panel/button colors.");
}
void authored_scroll_tests() {
    using namespace poima;using namespace poima::ui;const auto panel=stable_id('1');Definition definition{{panel,"","Scroller",Kind::panel}};
    Layout layout;layout.position=Position::absolute;layout.left=Length{20};layout.top=Length{20};layout.width=Length{180};layout.height=Length{100};layout.padding=std::array<double,4>{0,0,0,0};layout.gap=5;layout.overflow=Overflow::auto_scroll;definition[0].layout=layout;Style style;style.border_width=0;definition[0].style=style;
    for(char n='2';n<='6';++n) {Element e{stable_id(n),panel,"Item",Kind::button,"Item","item"};Layout child;child.height=Length{40};child.shrink=0;e.layout=child;definition.push_back(e);}
    Model model(definition);UiPresenter p;p.frame(model.presentation(),320,180);const auto last=stable_id('6');check(!control(p,last).hittable,"Clipped control remained presentation-hittable.");
    const auto first=control(p,stable_id('2'));rectangle(first.clip,{20,20,200,120});check(!p.input({UiInputKind::pointer_down,40,125}).consumed,"Scroller captured input outside its clipped extent.");p.input({UiInputKind::pointer_up,40,125});
    for(int i=0;i<5;++i)p.input({UiInputKind::focus_next});p.frame(model.presentation(),320,180);check(control(p,last).hittable,"Visual-order focus failed to reveal clipped authored control.");
    check(p.input({UiInputKind::pointer_wheel,40,40,-100}).consumed,"Authored scroller did not own wheel input.");p.frame(model.presentation(),320,180);check(control(p,stable_id('2')).hittable && !control(p,last).hittable,"Authored scroller did not apply bounded wheel motion/clipping.");
}
void focus_accessibility_tests() {
    using namespace poima;using namespace poima::ui;
    const auto clipping=stable_id('1'),clipped=stable_id('2'),covered=stable_id('3'),second=stable_id('4'),
        first=stable_id('5'),cover=stable_id('6');
    Definition definition{{clipping,"","Clip",Kind::panel},{clipped,clipping,"Clipped",Kind::button,"Clipped","clipped"},
        {covered,"","Covered",Kind::button,"Covered","covered"},{second,"","Image button",Kind::button,"","second"},
        {first,"","First",Kind::button,"First","first"},{cover,"","Cover",Kind::panel}};
    const auto absolute=[](double x,double y,double width,double height,std::int32_t order=0) {
        Layout layout;layout.position=Position::absolute;layout.left=Length{x};layout.top=Length{y};
        layout.width=Length{width};layout.height=Length{height};layout.order=order;return layout;
    };
    definition[0].layout=absolute(20,10,100,35);
    definition[0].layout->overflow=Overflow::hidden;
    definition[1].layout=absolute(0,50,100,35);
    definition[2].layout=absolute(20,60,100,35);
    definition[3].layout=absolute(20,160,100,35,2);
    definition[4].layout=absolute(20,110,100,35,1);
    definition[5].layout=absolute(20,60,100,35,3);
    Style authored;authored.background_color="#aa3322";authored.border_width=2;
    authored.border_color="#552233";authored.border_radius=8;
    authored.focus=ColorState{std::nullopt,"#335544","#665577"};definition[4].style=authored;
    Style artwork;artwork.image=Image{std::string(64,'7'),ImageFit::stretch,
        std::make_shared<const TextureImage>(TextureImage{true,{{1,1,{20,190,70,255}}}}),std::nullopt,std::nullopt};
    definition[3].style=artwork;
    Model model(definition);UiPresenter p;const auto projection=model.presentation();
    const auto before=p.frame(projection,320,220);const auto before_first=control(p,first);
    const std::array<std::uint8_t,4> dark{16,20,24,255},light{255,255,255,255};
    check(!control(p,clipped).hittable && !control(p,covered).hittable,"Focus fixture fails to clip or cover its unusable buttons.");
    check(!color(*before,dark),"An unfocused authored button displays a focus ring.");
    p.input({UiInputKind::pointer_move,40,120});
    check(!color(*p.frame(projection,320,220),dark),"Pointer hover displays the focus ring.");

    check(p.input({UiInputKind::focus_next}).focused==first,"Focus did not skip clipped and covered controls in authored order.");
    const auto first_frame=p.frame(projection,320,220);const auto first_control=control(p,first);
    rectangle(first_control.bounds,before_first.bounds);
    check(first_control.focused && color(*first_frame,dark) && color(*first_frame,light) &&
        color(*first_frame,{51,85,68,255}) && color(*first_frame,{102,85,119,255}),
        "The focus ring or authored focus colors did not render.");
    check(p.input({UiInputKind::focus_previous}).focused==second,"Reverse focus did not wrap in authored order.");
    const auto image_frame=p.frame(projection,320,220);
    bool image_drawn=false,ring_over_image=false;
    const std::vector<std::uint8_t> pixels{20,190,70,255};
    for(const auto& draw:image_frame->draws) {
        if(draw.texture!=ui_white_texture) {
            const auto& texture=image_frame->textures.at(draw.texture);
            if(texture.width==1 && texture.height==1 && texture.rgba==pixels)image_drawn=true;
        } else if(image_drawn) {
            for(std::uint32_t i=0;i<draw.index_count;++i)
                if(image_frame->vertices.at(image_frame->indices.at(draw.first_index+i)).color==dark)ring_over_image=true;
        }
    }
    check(control(p,second).focused && image_drawn && ring_over_image,"Focusing the image button lost its art or focus ring.");
    p.input({UiInputKind::accept_down});check(p.input({UiInputKind::accept_up}).activated==second,"The focused image button did not activate.");
    p.input({UiInputKind::pointer_down,40,120});
    check(p.input({UiInputKind::pointer_up,40,120}).activated==first,"The focus ring changed the pointer target.");
    p.input({UiInputKind::pointer_down,40,20});
    check(!p.input({UiInputKind::pointer_up,40,20}).activated,"Panel padding activated a button.");
    check(control(p,first).focused && color(*p.frame(projection,320,220),dark),
        "Clicking a panel made retained button focus invisible.");
    p.reset_input();check(!color(*p.frame(projection,320,220),dark),"Input reset left a focus ring visible.");
}
void mixed_root_tests() {
    using namespace poima;using namespace poima::ui;const auto canvas=stable_id('1'),authored=stable_id('2'),legacy=stable_id('8'),old_button=stable_id('9');
    Definition d{{canvas,"","Authored root",Kind::panel},{authored,canvas,"Authored",Kind::button,"New","new"},{legacy,"","Legacy root",Kind::panel},{old_button,legacy,"Legacy",Kind::button,"Old","old"}};
    Layout root;root.position=Position::absolute;root.left=Length{80,LengthUnit::percent};root.top=Length{20};root.width=Length{100};root.height=Length{40};root.padding=std::array<double,4>{0,0,0,0};root.order=-100;d[0].layout=root;Style style;style.border_width=0;d[0].style=style;
    Layout child;child.height=Length{40};child.shrink=0;d[1].layout=child;
    Model model(d);UiPresenter p;p.frame(model.presentation(),640,360);rectangle(control(p,authored).bounds,{512,20,612,60});
    const auto old=control(p,old_button);check(old.bounds[0]>0 && old.bounds[2]<320,"Explicit canvas displaced the retained legacy sidebar.");
    // Separate legacy/sidebar and authored/canvas groups intentionally keep
    // traversal group-local instead of interleaving their differently laid-out roots.
    const auto rows=p.inspect();check(rows.size()==2 && rows[0].id==old_button && rows[1].id==authored,"Mixed-root traversal groups changed unexpectedly.");
}
void document_input_tests() {
    using namespace poima;UiDocumentSource source;const auto font=embedded_ui_font();source.fonts.push_back({"Input Test",{font.begin(),font.end()}});
    source.rml=R"(<rml><head><style>body {margin:0px;font-family:Input Test;} #region {position:absolute;left:20px;top:20px;width:80px;height:40px;overflow:hidden;clip:always;} button {position:absolute;left:0px;top:0px;width:100px;height:40px;margin:0px;padding:0px;border-width:0px;transform:translateX(30px);}</style></head><body><div id="region"><button id="button"></button></div></body></rml>)";
    source.elements.push_back({"button",UiElementKind::button,"go"});source.hit_regions.push_back("region");
    UiDocument doc(source);doc.frame(320,180,1,0);
    check(doc.pointer_target(60,30).button=="button","Transformed exact pointer hit failed.");
    check(!doc.pointer_target(110,30).button,"Ancestor clipping failed pointer target.");
    check(doc.pointer_target(25,30).region && !doc.pointer_target(25,30).button,"Panel padding did not form a distinct hit region.");
    doc.set_enabled("button",false);check(doc.pointer_target(60,30).button=="button" && !doc.focus("button"),"Disabled capture/focus separation failed.");
    doc.set_enabled("button",true);check(doc.focus("button"),"Real document focus failed.");
    source.hit_regions.push_back("button");rejects([&]{UiDocument invalid(source);});
}
void changing_hud_tests() {
    using namespace poima;using namespace poima::ui;
    const std::string panel(32,'1'),label(32,'2'),button(32,'3');
    Model model({{panel,"","Panel",Kind::panel},{label,panel,"HUD",Kind::label,"Health 100"},{button,panel,"Button",Kind::button,"Resume","resume"}});
    UiPresenter presenter;presenter.frame(model.presentation(),640,480);
    float x=0,y=0;bool found=false;
    for(int yy=0;yy<240 && !found;yy+=4)for(int xx=0;xx<300 && !found;xx+=4) {
        presenter.input({UiInputKind::pointer_down,float(xx),float(yy)});
        if(presenter.input({UiInputKind::pointer_up,float(xx),float(yy)}).activated==button) {found=true;x=float(xx);y=float(yy);}
    }
    check(found,"HUD button could not be located.");
    presenter.input({UiInputKind::pointer_down,x,y});
    auto stale=presenter.input({UiInputKind::pointer_up,x,y},false);
    check(stale.consumed && !stale.activated,"Stale release escaped UI ownership or activated.");
    check(presenter.input({UiInputKind::pointer_down,x,y},false).consumed,"Stale visible button leaked pointer down.");
    presenter.frame(model.presentation(),640,480);
    stale=presenter.input({UiInputKind::pointer_up,x,y});
    check(stale.consumed && !stale.activated,"Redraw rearmed a consume-only gesture.");
    check(!presenter.input({UiInputKind::pointer_down,639,479},false).consumed,"Stale nonmodal UI swallowed outside input.");
    check(!presenter.input({UiInputKind::pointer_up,639,479},false).consumed,"Stale nonmodal UI captured an outside release.");
    presenter.input({UiInputKind::accept_down});
    stale=presenter.input({UiInputKind::accept_up},false);
    check(stale.consumed && !stale.activated,"Stale accept release activated or leaked.");

    presenter.input({UiInputKind::pointer_down,x,y});
    model.edit(0,{{label,"Health 099"}});presenter.frame(model.presentation(),640,480);
    check(presenter.input({UiInputKind::pointer_up,x,y}).activated==button,"Ordinary HUD tick cancelled held click.");
    presenter.input({UiInputKind::accept_down});
    model.edit(1,{{label,"Health 098"}});presenter.frame(model.presentation(),640,480);
    check(presenter.input({UiInputKind::accept_up}).activated==button,"Ordinary HUD tick cancelled held keyboard accept.");
    presenter.input({UiInputKind::pointer_down,x,y});
    model.edit(2,{{label,"Health\nHealth\nHealth\nHealth"}});presenter.frame(model.presentation(),640,480);
    auto release=presenter.input({UiInputKind::pointer_up,x,y});
    check(release.consumed && !release.activated,"Reflow retained armed pointer or leaked owned release.");
    presenter.input({UiInputKind::accept_down});
    model.edit(3,{{label,"Health 097"}});presenter.frame(model.presentation(),640,480);
    check(!presenter.input({UiInputKind::accept_up}).activated,"Reflow retained armed keyboard accept.");
    presenter.input({UiInputKind::accept_down});
    model.edit(4,{{button,std::nullopt,std::nullopt,false}});presenter.frame(model.presentation(),640,480);
    check(!presenter.input({UiInputKind::accept_up}).activated,"Disabled replacement retained armed accept.");
    model.edit(5,{{button,std::nullopt,std::nullopt,true}},panel);presenter.frame(model.presentation(),640,480);
    check(presenter.input({UiInputKind::pointer_down,639,479}).consumed && presenter.input({UiInputKind::pointer_up,639,479}).consumed,"Modal leaked outside pointer input.");
    presenter.input({UiInputKind::focus_next});presenter.input({UiInputKind::accept_down});
    model.edit(6,{},std::string{});presenter.frame(model.presentation(),640,480);
    check(!presenter.input({UiInputKind::accept_up}).activated,"Modal ownership change retained armed accept.");
}
void input_tests() {
    using namespace poima;using namespace poima::ui;
    const std::string panel(32,'1'),button(32,'2');
    Model model({{panel,"","Panel",Kind::panel},{button,panel,"Button",Kind::button,"Go","go"}});
    UiPresenter presenter;rejects([&]{presenter.input({UiInputKind::focus_next});});
    auto projection=model.presentation();auto before=presenter.frame(projection,640,480);
    auto focus=presenter.input({UiInputKind::focus_next});check(focus.consumed && focus.focused==button,"Logical focus failed.");
    auto feedback=presenter.frame(projection,640,480);check(feedback!=before && feedback->revision>before->revision,"Focus failed to invalidate packet.");
    presenter.input({UiInputKind::accept_down});presenter.input({UiInputKind::accept_down});
    check(presenter.input({UiInputKind::accept_up}).activated==button,"Focused release failed.");
    check(!presenter.input({UiInputKind::accept_up}).activated,"Repeated release activated twice.");
    presenter.input({UiInputKind::accept_down});presenter.frame(projection,800,600);
    check(!presenter.input({UiInputKind::accept_up}).activated,"Resize retained armed accept.");
    model.edit(0,{{button,"Changed"}});projection=model.presentation();presenter.frame(projection,640,480);
    check(presenter.input({UiInputKind::accept_down}).focused==button,"Projection replacement lost focus.");
    check(presenter.input({UiInputKind::accept_up}).activated==button,"Preserved focus failed.");
    presenter.reset_input();float hit_x=0,hit_y=0;bool hit=false;
    for(int y=0;y<160 && !hit;y+=4)for(int x=0;x<300 && !hit;x+=4) {
        presenter.input({UiInputKind::pointer_down,float(x),float(y)});
        if(presenter.input({UiInputKind::pointer_up,float(x),float(y)}).activated==button) {hit=true;hit_x=float(x);hit_y=float(y);}
    }
    check(hit,"Default button is not pointer-addressable.");
    check(presenter.input({UiInputKind::pointer_down,hit_x,hit_y}).consumed,"Pointer down leaked.");
    presenter.input({UiInputKind::pointer_move,639,479});
    const auto dragged=presenter.input({UiInputKind::pointer_up,639,479});check(dragged.consumed && !dragged.activated,"Drag-off release leaked or activated.");
    presenter.input({UiInputKind::pointer_down,hit_x,hit_y});presenter.input({UiInputKind::pointer_leave});
    check(!presenter.input({UiInputKind::pointer_up,hit_x,hit_y}).activated,"Leave retained armed pointer.");
    rejects([&]{presenter.input({UiInputKind::pointer_wheel,0,0,101});});
    model.edit(1,{{button,std::nullopt,std::nullopt,false}});projection=model.presentation();presenter.frame(projection,640,480);
    check(!presenter.input({UiInputKind::accept_down}).focused,"Disabled target retained focus.");
    check(presenter.input({UiInputKind::pointer_down,hit_x,hit_y}).consumed,"Disabled button leaked gesture.");
    check(!presenter.input({UiInputKind::pointer_up,hit_x,hit_y}).activated,"Disabled button activated.");
    auto id=[](int n){const auto digits=std::to_string(n);return std::string(32-digits.size(),'0')+digits;};
    Definition long_menu{{id(1),"","Long menu",Kind::panel}};
    for(int n=2;n<=25;++n)long_menu.push_back({id(n),id(1),"Button",Kind::button,"Long menu button","go"});
    Model scrolling(long_menu);UiPresenter menu;const auto menu_projection=scrolling.presentation();menu.frame(menu_projection,640,240);
    for(int n=2;n<=25;++n)check(menu.input({UiInputKind::focus_next}).focused==id(n),"Stable focus order skipped an offscreen eligible button.");
    menu.frame(menu_projection,640,240);bool last_visible=false;
    for(int y=0;y<240 && !last_visible;y+=4) {
        menu.input({UiInputKind::pointer_down,40,float(y)});
        last_visible=menu.input({UiInputKind::pointer_up,40,float(y)}).activated==id(25);
    }
    check(last_visible,"Keyboard focus did not scroll the last button into actual pointer view.");
    check(menu.input({UiInputKind::pointer_wheel,40,40,-100}).consumed,"Scrollable panel did not consume wheel.");
    menu.frame(menu_projection,640,240);bool first_visible=false;
    for(int y=0;y<240 && !first_visible;y+=4) {
        menu.input({UiInputKind::pointer_down,40,float(y)});
        first_visible=menu.input({UiInputKind::pointer_up,40,float(y)}).activated==id(2);
    }
    check(first_visible,"Wheel did not instantly scroll to the first button.");
    check(menu.input({UiInputKind::pointer_down,295,15}).consumed,"Scrollbar drag was not owned by UI.");
    menu.input({UiInputKind::pointer_move,295,225});
    check(!menu.input({UiInputKind::pointer_up,295,225}).activated,"Scrollbar drag activated a button.");
    menu.frame(menu_projection,640,240);last_visible=false;
    for(int y=0;y<240 && !last_visible;y+=4) {
        menu.input({UiInputKind::pointer_down,40,float(y)});
        last_visible=menu.input({UiInputKind::pointer_up,40,float(y)}).activated==id(25);
    }
    check(last_visible,"Scrollbar thumb drag did not expose last button.");
}
}

void layout_observation_tests() {
    using namespace poima;using namespace poima::ui;
    const auto button=stable_id('1');Element e{button,"","Bottom",Kind::button,"Bottom","bottom"};
    Layout l;l.position=Position::absolute;l.left=Length{24};l.top=Length{420};
    l.width=Length{180};l.height=Length{36};l.padding=std::array<double,4>{0,0,0,0};e.layout=l;
    Style s;s.font_size=16;s.border_width=0;e.style=s;Model model({e});UiPresenter p;
    check(!p.layout_observation(),"Unframed presenter fabricated observations.");
    auto frame=p.frame(model.presentation(),960,540,1.25f);const auto frozen=p.layout_observation();
    check(frozen && frozen->projection==model.presentation() && frozen->generation==frame->revision &&
        frozen->width==960 && frozen->height==540 && frozen->scale==1.25f,"Layout/frame ownership tags differ.");
    const auto storage=frozen->controls;
    check(storage && storage.use_count()>=3 && p.layout_observation()->controls==storage,
        "Presenter duplicated rather than shared its document's immutable control storage.");
    const auto original=storage->at(0);rectangle(original.bounds,{30,525,255,570});
    rectangle(original.clip,{0,0,960,540});check(std::abs(original.font_size_px-20)<.01f,"Computed dp font scale differs.");
    check(original.hittable && p.input({UiInputKind::pointer_down,40,530}).consumed &&
        p.input({UiInputKind::pointer_up,40,530}).activated==button,"Actual clipped pointer target differs from observation.");
    check(!p.input({UiInputKind::pointer_down,40,545}).consumed &&
        !p.input({UiInputKind::pointer_up,40,545}).activated,"Out-of-viewport button activated.");
    // Reading is immutable and must not rebuild even after a pending UI edit.
    model.edit(0,{{button,"Changed",false}});check(p.layout_observation()==frozen &&
        frozen->controls->at(0).text=="Bottom" && frozen->controls->at(0).visible,"Read fabricated newer presentation state.");
    p.frame(model.presentation(),960,540,1.25f);const auto hidden=p.layout_observation();
    check(hidden!=frozen && hidden->controls!=storage && !hidden->controls->at(0).visible && !hidden->controls->at(0).hittable &&
        storage->at(0).visible && storage->at(0).text=="Bottom","New frame mutated a retained old control storage.");
    rejects([&]{p.frame(model.presentation(),0,720,2);});
    check(p.layout_observation()==hidden,"Rejected frame overwrote the last successful observation.");
    p.frame(model.presentation(),1280,720,2);const auto resized=p.layout_observation();
    check(resized->width==1280 && resized->height==720 && std::abs(resized->controls->at(0).font_size_px-32)<.01f,
        "Resize/DPI observations do not follow the actual computed document.");
    std::shared_ptr<const std::vector<UiElementInspection>> orphan;
    {
        Model temporary_model({e});UiPresenter temporary;
        temporary.frame(temporary_model.presentation(),960,540,1.25f);
        orphan=temporary.layout_observation()->controls;
        check(orphan && orphan.use_count()>=3,"Temporary presenter did not share document storage.");
    }
    check(orphan.use_count()==1 && orphan->size()==1 && orphan->at(0).id==button &&
        orphan->at(0).text=="Bottom" && orphan->at(0).action=="bottom" && orphan->at(0).hittable,
        "Control storage did not survive document/presenter/projection destruction.");
    rectangle(orphan->at(0).bounds,{30,525,255,570});
}

int main() {try {
    layout_observation_tests();
    fallback_wrapping_tests();
    authored_layout_tests();
    authored_scroll_tests();
    focus_accessibility_tests();
    mixed_root_tests();
    document_input_tests();
    input_tests();
    changing_hud_tests();
    using namespace poima;using namespace poima::ui;
    const std::string panel(32,'1'),label(32,'2'),button(32,'3');
    Model model({{panel,"","Menu",Kind::panel},{label,panel,"Status",Kind::label,"Health 100"},
        {button,panel,"Resume",Kind::button,"Resume","resume"}});
    auto initial=model.presentation();check(initial==model.presentation(),"Unchanged model lost projection identity.");
    Model copy=model;check(copy.presentation()==initial,"Model copy did not share immutable projection.");
    UiPresenter presenter;auto packet=presenter.frame(initial,640,480);
    check(!packet->draws.empty() && !packet->textures.empty(),"Embedded font/default layout produced no textured UI.");
    check(packet==presenter.frame(initial,640,480),"Unchanged presentation missed cache.");
    auto resized=presenter.frame(initial,800,600);check(resized!=packet && resized->width==800,"Extent did not invalidate layout.");
    auto scaled=presenter.frame(initial,800,600,2);check(scaled!=resized,"Scale did not invalidate layout.");
    rejects([&]{model.edit(9,{{label,"Rejected"}});});check(model.presentation()==initial,"Rejected edit invalidated projection.");
    const auto saved=model.save();
    model.edit(0,{{label,"<img src='missing.png'/> & literal"}});
    auto edited=model.presentation();check(edited!=initial && edited->revision==1 && copy.presentation()==initial,"Edit mutated shared projection.");
    check(initial->elements[1].element.text=="Health 100","Old projection was mutated.");
    auto literal=presenter.frame(edited,640,480);check(!literal->draws.empty() && literal->revision>scaled->revision,"Literal text/revision failed.");
    model.load(saved);check(model.presentation()!=edited && model.presentation()->revision==0,"Load did not invalidate projection.");
    model.edit(0,{{panel,std::nullopt,false}});
    check(!model.presentation()->elements[2].eligible && !model.presentation()->elements[2].effective_visible,"Inherited visibility not projected.");
    check(presenter.frame(model.presentation(),640,480)->draws.empty(),"Hidden tree still rendered.");
    rejects([&]{presenter.frame(initial,0,480);});
    auto malformed=std::make_shared<Presentation>(*initial);malformed->elements[0].element.parent=panel;
    rejects([&]{presenter.frame(malformed,640,480);});
    std::cout<<"Immutable UI projection, pointer/focus ownership, HUD gesture preservation, modal/reflow cancellation, scrollbar/wheel/focus scrolling, embedded font, literal text and cache invalidation passed.\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
