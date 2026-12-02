// SPDX-License-Identifier: Apache-2.0
#include "poima/assets.hpp"
#include <array>
#include <iostream>
#include <string_view>

namespace {
bool check(std::span<const std::byte> bytes, std::string_view expected, std::string_view label) {
    if (poima::sha256(bytes) == expected) return true;
    std::cerr << "SHA-256 mismatch for " << label << " (" << bytes.size() << " bytes)\n";
    return false;
}
}

int main() {
    const std::pair<std::string, std::string_view> vectors[] = {
        {"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
        {"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"},
        {"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
         "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"},
        {std::string(1000000, 'a'), "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"},
    };
    for (const auto& [input, expected] : vectors)
        if (!check(std::as_bytes(std::span(input)), expected, "known answer")) return 1;

    // Independent Python hashlib values for the first N bytes of
    // bytes((37 * i + 11) % 256 for i in range(N)).
    const std::pair<std::size_t, std::string_view> boundaries[] = {
        {55, "2900465fcb533e05a158fd2b3be0e5e3b03740d83060aa3580e0d98a96bf2384"},
        {56, "31454ff48ef36af2f08fd511bdc37d9d5855ac23e992e5ff5445cb6b7674a674"},
        {63, "5f6401b96532c36de4e65beec0409b69b1d181864c8009b7a04f43e5d56350d1"},
        {64, "94eb5de4943613fd048dc93393ab06877405faa39c11f53e9386083339833e7e"},
        {65, "fc518669b6eb4b4dd91827ecacef86689c725bd5bab888fd3b26dbb196eec954"},
        {119, "b0dc41b1a384e2f1203f0351b38fbeaafceef577ce1191d5bfc25da39f721eae"},
        {120, "5df24dd802ac26132ce608dcb5f09841eef039ee0f152acf98d26d17fe4e88e6"},
        {127, "0fe729ff19257bd6fec853acc2ea355f6b34b58e6c0f684c3e188fcdfcd9baae"},
        {128, "0aedd4856f8eba0963627336ad5144a9a7dbe12498e6066f0165fc97d8ddee4c"},
        {129, "4f1757ae4bffbae86d775b831765b75af154d52f7deaa46dd378051a2d3ad57f"},
        {1025, "7bec35b7137ed53c8a2f2e7d254838c9bbd8b0d3cd93f8d006fc776f8d50ce15"},
    };
    alignas(16) std::array<std::byte, 1026> buffer{};
    const auto unaligned = std::span(buffer).subspan(1);
    for (std::size_t i = 0; i < unaligned.size(); ++i)
        unaligned[i] = static_cast<std::byte>((37 * i + 11) % 256);
    for (const auto& [size, expected] : boundaries)
        if (!check(unaligned.first(size), expected, "unaligned padding boundary")) return 1;

    std::cout << "SHA-256 known answers, padding boundaries and unaligned inputs passed.\n";
}
