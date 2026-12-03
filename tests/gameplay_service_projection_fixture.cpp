// SPDX-License-Identifier: Apache-2.0
#include "gameplay_service_projection_fixture.hpp"
// This compiled C++ fixture exercises the native ABI directly.
using namespace service_projection_fixture;
#ifdef _WIN32
#define POIMA_TEST_EXPORT __declspec(dllexport)
#else
#define POIMA_TEST_EXPORT __attribute__((visibility("default")))
#endif
extern "C" POIMA_TEST_EXPORT int32_t POIMA_CALL poima_gameplay_entry(void* source, int32_t bytes) {
    if (!source || bytes != sizeof(PoimaGameCall)) return 1;
    auto& call = *static_cast<PoimaGameCall*>(source);
    auto reply = [&](const std::string& data) {
        if (data.size() < call.output_capacity)
            std::memcpy(call.output, data.c_str(), data.size() + 1);
    };
    try {
        need(call.version == 1, "Incorrect entry ABI");
        switch(call.operation) {
        case 1: {
            const auto load = Json::parse(call.text);
            auto manifest = schema();
            manifest["handle"] = 1;
            manifest["requirements"] = load.at("host_contract");
            manifest["diagnostics"] = {{"dynamic_code_supported",false},{"dynamic_code_compiled",false}};
            reply(manifest.dump());
            break;
        }
        case 2: {
            need(call.handle == 1 && call.state_bytes == 8, "Incorrect initialization ABI");
            break;
        }
        case 3: case 6: {
            need(call.handle == 1 && call.state_bytes == 8 && call.services && call.services->context, "Incorrect call ABI");
            auto& host = *static_cast<Host*>(call.services->context);
            need(call.services->bytes == contract(host.early, host.outer).services_bytes, "Unexpected projected size");
            need(call.tick == (call.operation == 3 ? 41u : 42u), "Unexpected callback tick");
            if (call.operation == 3) {
                need(call.input_count == 1 && call.inputs && call.inputs[0].buttons == 2, "Incorrect Tick arguments");
            } else {
                need(call.input_count == 0 && !call.inputs, "Incorrect Control arguments");
            }
            inspect(*call.services, host);
            std::array<int, 2> state{};
            std::memcpy(state.data(), call.state, sizeof(state));
            ++state[0];
            state[1] = static_cast<int>(call.services->bytes);
            std::memcpy(call.state, state.data(), sizeof(state));
            break;
        }
        case 4: break;
        default: throw std::runtime_error("Unexpected operation");
        }
        return 0;
    } catch (const std::exception& error) {
        reply(error.what());
        return 1;
    }
}
