// SPDX-License-Identifier: Apache-2.0
#include "profiler_service.hpp"
#include <iostream>
#include <stdexcept>
using namespace poima::profiling;
using Json=nlohmann::json;
namespace {
void check(bool value,const char* message) { if(!value)throw std::runtime_error(message); }
template<class F> void rejects(F action,int code,const char* message) {
    try { action(); }catch(const ServiceError& error) { check(error.code==code,"Unexpected service error code.");return; }
    throw std::runtime_error(message);
}
constexpr auto a="00000000000000000000000000000001",b="00000000000000000000000000000002";
Json start(const char* capture,Json previous=nullptr,unsigned capacity=256) {
    return {{"capture_id",capture},{"expected_capture_id",previous},{"capacity",capacity}};
}
void check_geometry_uploads() {
    Service service;
    auto request=start(a,nullptr,2048);
    request["geometry_uploads"]=1;
    rejects([&]{service.dispatch("profiler.start",request);},-32602,"Non-Boolean geometry opt-in accepted.");
    request["geometry_uploads"]=true;
    const auto enabled=service.dispatch("profiler.start",request);
    check(enabled.at("geometry_upload_capacity")==1024,"Geometry detail capacity differs.");
    auto changed=request;
    changed["geometry_uploads"]=false;
    rejects([&]{service.dispatch("profiler.start",changed);},-32009,"Changed geometry retry accepted.");
    const std::string asset(64,'a');
    GeometryUpload upload{.vertex_bytes=192,.index_bytes=12,.color_bytes=64,.primitive=2,.lod=1,
                          .consumer=GeometryConsumer::shadow};
    std::copy(asset.begin(),asset.end(),upload.asset.begin());
    std::uint64_t invalid_prep=0,valid_prep=0,first_batch=0;
    {
        Binding binding(&service.recorder(),Source::request);
        check(geometry_uploads_requested(),"Opted-in recording is unavailable.");
        try {
            Scope preparation("renderer.prepare");
            invalid_prep=preparation.id();
            {
                Scope batch("renderer.asset_upload");
                first_batch=batch.id();
                check(record_geometry_upload(upload),"Geometry row rejected.");
                counter("renderer.asset_upload_preparation_id",invalid_prep);
                counter("renderer.asset_upload_batch_wait_ns",90);
            }
            throw std::runtime_error("Rejected later drawable submission.");
        } catch(const std::runtime_error& error) {
            check(std::string_view(error.what())=="Rejected later drawable submission.","Unexpected failure path.");
        }
        DeferredContext ticket;
        {
            Scope preparation("renderer.prepare");
            valid_prep=preparation.id();
            ticket=capture_deferred();
            Scope batch("renderer.asset_upload");
            for(unsigned i=1;i<1024;++i)check(record_geometry_upload(upload),"Detail overflowed early.");
            check(!record_geometry_upload(upload) && geometry_uploads_requested(),"Detail cap sealed ordinary profiling.");
            counter("renderer.asset_geometry_detail_overflow_bytes",268);
        }
        ticket.set_render_submission({12,19});
        check(deferred_counter(ticket,"renderer.asset_upload_preparation",valid_prep),"Accepted preparation join missing.");
    }
    service.dispatch("profiler.stop",{{"capture_id",a}});
    const auto first=service.dispatch("profiler.events",{{"capture_id",a},{"limit",8}}).at("events");
    check(first[0].at("failed") && !first[0].contains("render_submission"),"Rejected preparation was attributed to a submission.");
    const auto& row=first[2];
    const Json expected={{"asset",asset},{"vertex_bytes",192},{"index_bytes",12},{"color_bytes",64},
                         {"primitive",2},{"lod",1},{"consumer","shadow"}};
    check(row.at("parent")==first_batch && row.at("value")==268 && row.at("geometry_upload")==expected,
          "Resource row lost its batch identity or byte breakdown.");
    const auto tail=service.dispatch("profiler.events",{{"capture_id",a},{"offset",1024},{"limit",16}}).at("events");
    check(tail.back().at("value")==valid_prep && tail.back().at("render_submission").at("submission_id")==19,
          "Accepted preparation join lost its native submission.");
    const auto exported=service.dispatch("profiler.export",{{"capture_id",a}});
    bool available=false;
    for(const auto& event:exported.at("trace").at("traceEvents")) {
        if(event.at("name")=="renderer.asset_geometry_upload_bytes") {
            check(event.at("args").at("geometry_upload")==expected,"Export lost geometry detail.");
            available=true;
        }
    }
    check(available,"Trace omitted geometry rows.");
    const auto disabled=service.dispatch("profiler.start",start(b,a));
    check(!disabled.contains("geometry_uploads"),"Default capture changed geometry response.");
    Binding binding(&service.recorder());
    check(!record_geometry_upload(upload),"Disabled profiling emitted geometry detail.");
}

}
int main() {
    try {
        check_geometry_uploads();
        Service service;
        check(service.dispatch("profiler.status",Json::object()).at("state")=="empty","Fresh service state differs.");
        rejects([&]{service.dispatch("profiler.start",start(a,nullptr,63));},-32602,"Invalid capacity accepted.");
        auto accepted=service.dispatch("profiler.start",start(a));check(!accepted.at("replayed"),"First start reported retry.");
        {
            Binding binding(&service.recorder(),Source::request);
            SessionScope session("0123456789abcdef0123456789abcdef");
            Scope root("request",42);
            root.set_render_submission({12,19});
            for(std::uint64_t i=1;i<=100;++i)counter("known.samples",i);
            check(deferred_counter(capture_deferred({12,19}),"gpu.test.ns",250,Kind::gpu),
                "Deferred GPU record was rejected.");
            check(service.dispatch("profiler.start",start(a)).at("replayed"),"Exact start was not idempotent.");
            rejects([&]{service.dispatch("profiler.start",start(a,nullptr,128));},-32009,"Changed start retry accepted.");
            rejects([&]{service.dispatch("profiler.summary",{{"capture_id",a}});},-32009,"Unsealed capture could be read.");
            service.dispatch("profiler.stop",{{"capture_id",a}});
            rejects([&]{service.dispatch("profiler.export",{{"capture_id",a}});},-32009,"Stopped but open scope could be exported.");
            rejects([&]{service.dispatch("profiler.start",start(b,a));},-32009,"Open scope invalidated by restart.");
        }
        const auto sealed=service.dispatch("profiler.status",Json::object());
        check(sealed.at("state")=="stopped" && sealed.at("open")==0 && sealed.at("count")==102,"Sealed status lost records.");
        const auto summary=service.dispatch("profiler.summary",{{"capture_id",a}});
        bool known=false,gpu=false;
        for(const auto& row:summary.at("groups")) {
            if(row.at("name")=="known.samples") {
                known=true;check(row.at("samples")==100 && row.at("min")==1 && row.at("max")==100 && row.at("mean")==50.5 && row.at("p50")==50 && row.at("p95")==95 && row.at("p99")==99,"Known sample percentiles/mean differ.");
            }
            if(row.at("name")=="gpu.test.ns") {gpu=true;check(row.at("kind")=="gpu" && row.at("unit")=="ns" && row.at("mean")==250,"GPU durations treated as CPU timeline.");}
        }
        check(known && gpu,"Summary omitted sample groups.");
        Json joined=Json::array();unsigned offset=0;
        for(;;) {
            const auto page=service.dispatch("profiler.events",{{"capture_id",a},{"offset",offset},{"limit",17}});
            check(page.at("events").size()<=17 && page.at("total")==102,"Page bounds differ.");
            for(const auto& row:page.at("events"))joined.push_back(row);
            if(page.at("next_offset").is_null())break;
            offset=page.at("next_offset").get<unsigned>();
        }
        check(joined.size()==102 && joined[0].at("id")==1 && joined[101].at("id")==102 && joined[1].at("parent")==1 && joined[1].at("tick")==42,"Paging lost order/parent/tick metadata.");
        check(joined[1].at("session")=="0123456789abcdef0123456789abcdef","Event session metadata missing.");
        const Json submission={{"renderer_id",12},{"submission_id",19}};
        check(joined[0].at("render_submission")==submission && joined[101].at("render_submission")==submission &&
            !joined[1].contains("render_submission"),"Paged submission identity differs.");
        check(joined[0].at("thread").get<std::uint64_t>()!=0 && joined[1].at("thread")==joined[0].at("thread"),"Owner events lost their actual CPU thread identity.");
        const auto exported=service.dispatch("profiler.export",{{"capture_id",a}});
        bool cpu_export=false,gpu_export=false;
        for(const auto& row:exported.at("trace").at("traceEvents")) {
            if(row.at("name")=="request") {cpu_export=true;check(row.at("tid")==joined[0].at("thread") && row.at("args").at("source")=="request","Trace export replaced the actual thread ID with a logical source lane.");check(row.at("ph")=="X" && row.at("dur").get<double>()==joined[0].at("duration_ns").get<double>()/1000.0,"Export CPU units differ.");}
            if(row.at("name")=="gpu.test.ns") {gpu_export=true;check(row.at("ph")=="C" && row.at("args").at("duration_ns")==250 && !row.contains("dur"),"GPU sample became an aligned span.");}
            if(row.at("name")=="request" || row.at("name")=="gpu.test.ns")
                check(row.at("args").at("render_submission")==submission,"Export lost the submission identity.");
        }
        check(cpu_export && gpu_export,"Export omitted actual observations.");
        rejects([&]{service.dispatch("profiler.events",{{"capture_id",b}});},-32009,"Stale capture read accepted.");
        rejects([&]{service.dispatch("profiler.events",{{"capture_id",a},{"offset",103}});},-32602,"Out-of-range page accepted.");
        rejects([&]{service.dispatch("profiler.status",{{"extra",true}});},-32602,"Unknown field accepted.");
        service.dispatch("profiler.start",start(b,a,64));
        {
            Binding binding(&service.recorder());
            for(unsigned i=0;i<65;++i)counter("fill",i);
        }
        const auto full=service.dispatch("profiler.status",Json::object());
        check(full.at("state")=="full" && full.at("count")==64 && full.at("dropped")==1,"Overflow did not auto-seal.");
        check(service.dispatch("profiler.events",{{"capture_id",b}}).at("events").size()==64,"Full capture is not readable.");
        rejects([&]{service.dispatch("profiler.start",start(a,b));},-32009,"Retired capture identity was reused.");
        check(service.dispatch("profiler.start",start(b,a,64)).at("replayed"),"Full capture retry restarted recording.");
        std::cout<<"profiler service: guards, immutable paging, retry, percentiles and trace export passed\n";return 0;
    }catch(const std::exception& error) { std::cerr<<error.what()<<'\n';return 1; }
}
