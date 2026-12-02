// SPDX-License-Identifier: Apache-2.0
#include "poima/assets.hpp"
#include <array>
#include <bit>
#include <cstring>

#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__)) && !defined(_MSC_VER)
#include <cpuid.h>
#include <immintrin.h>
#define POIMA_X86_SHA256 1
#endif

namespace poima {
namespace {
constexpr std::size_t block_bytes = 64;
constexpr std::uint32_t round_constants[64]{
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};

using State = std::array<std::uint32_t, 8>;

// SHA-256 compression and padding are specified by FIPS 180-4.
void compress_portable(State& state, const std::byte* input, std::size_t blocks) {
    auto* h = state.data();
    for (std::size_t block = 0; block < blocks; ++block, input += block_bytes) {
        std::uint32_t words[64];
        const auto* data = reinterpret_cast<const unsigned char*>(input);
        for (std::size_t i = 0; i < 16; ++i) {
            const auto* p = data + i * 4;
            words[i] = (std::uint32_t{p[0]} << 24) | (std::uint32_t{p[1]} << 16) |
                       (std::uint32_t{p[2]} << 8) | std::uint32_t{p[3]};
        }
        for (std::size_t i = 16; i < 64; ++i) {
            const auto a = words[i - 15];
            const auto b = words[i - 2];
            words[i] = (std::rotr(a, 7) ^ std::rotr(a, 18) ^ (a >> 3)) + words[i - 7] +
                       (std::rotr(b, 17) ^ std::rotr(b, 19) ^ (b >> 10)) + words[i - 16];
        }
        auto a = h[0], b = h[1], c = h[2], d = h[3];
        auto e = h[4], f = h[5], g = h[6], j = h[7];
        for (std::size_t i = 0; i < 64; ++i) {
            const auto t1 = j + (std::rotr(e, 6) ^ std::rotr(e, 11) ^ std::rotr(e, 25)) +
                            ((e & f) ^ (~e & g)) + round_constants[i] + words[i];
            const auto t2 = (std::rotr(a, 2) ^ std::rotr(a, 13) ^ std::rotr(a, 22)) +
                            ((a & b) ^ (a & c) ^ (b & c));
            j = g; g = f; f = e; e = d + t1;
            d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d;
        h[4] += e; h[5] += f; h[6] += g; h[7] += j;
    }
}

#if defined(POIMA_X86_SHA256)
bool cpu_has_sha256() {
    if (__get_cpuid_max(0, nullptr) < 7) return false;
    unsigned int eax, ebx, ecx, edx;
    __cpuid(1, eax, ebx, ecx, edx);
    const auto shuffle_features = bit_SSSE3 | bit_SSE4_1;
    if ((ecx & shuffle_features) != shuffle_features) return false;
    __cpuid_count(7, 0, eax, ebx, ecx, edx);
    return (ebx & (1u << 29)) != 0;
}

// SHA256RNDS2 consumes the state as two vectors of four words. This
// conversion stays outside the block loop so large spans reuse the layout.
__attribute__((target("sha,ssse3,sse4.1")))
void compress_x86_sha256(State& state, const std::byte* input, std::size_t blocks) {
    auto* first_words = reinterpret_cast<__m128i*>(state.data());
    auto* last_words = reinterpret_cast<__m128i*>(state.data() + 4);
    const auto first = _mm_shuffle_epi32(_mm_loadu_si128(first_words), 0xb1);
    auto cdgh = _mm_shuffle_epi32(_mm_loadu_si128(last_words), 0x1b);
    auto abef = _mm_alignr_epi8(first, cdgh, 8);
    cdgh = _mm_blend_epi16(cdgh, first, 0xf0);
    const auto byte_order = _mm_setr_epi8(3, 2, 1, 0, 7, 6, 5, 4, 11, 10, 9, 8, 15, 14, 13, 12);

    for (std::size_t block = 0; block < blocks; ++block, input += block_bytes) {
        const auto initial_abef = abef;
        const auto initial_cdgh = cdgh;
        __m128i words[4];
        for (std::size_t group = 0; group < 16; ++group) {
            const auto index = group % 4;
            if (group < 4) {
                const auto* data = reinterpret_cast<const __m128i*>(input + group * 16);
                words[index] = _mm_shuffle_epi8(_mm_loadu_si128(data), byte_order);
            } else {
                const auto prior = words[(index + 3) % 4];
                const auto boundary = _mm_alignr_epi8(prior, words[(index + 2) % 4], 4);
                const auto lower = _mm_sha256msg1_epu32(words[index], words[(index + 1) % 4]);
                words[index] = _mm_sha256msg2_epu32(_mm_add_epi32(lower, boundary), prior);
            }
            const auto* constants = reinterpret_cast<const __m128i*>(round_constants + group * 4);
            const auto rounds = _mm_add_epi32(words[index], _mm_loadu_si128(constants));
            cdgh = _mm_sha256rnds2_epu32(cdgh, abef, rounds);
            abef = _mm_sha256rnds2_epu32(abef, cdgh, _mm_shuffle_epi32(rounds, 0x0e));
        }
        abef = _mm_add_epi32(abef, initial_abef);
        cdgh = _mm_add_epi32(cdgh, initial_cdgh);
    }
    const auto last = _mm_shuffle_epi32(abef, 0x1b);
    cdgh = _mm_shuffle_epi32(cdgh, 0xb1);
    _mm_storeu_si128(first_words, _mm_blend_epi16(last, cdgh, 0xf0));
    _mm_storeu_si128(last_words, _mm_alignr_epi8(cdgh, last, 8));
}
#endif

using Compress = void (*)(State&, const std::byte*, std::size_t);

Compress select_compression() {
#if defined(POIMA_X86_SHA256)
    if (cpu_has_sha256()) return compress_x86_sha256;
#endif
    return compress_portable;
}
} // namespace

std::string sha256(std::span<const std::byte> bytes) {
    static const auto compress = select_compression();
    State state{0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    const auto blocks = bytes.size() / block_bytes;
    const auto remaining = bytes.size() % block_bytes;
    if (blocks) compress(state, bytes.data(), blocks);

    std::byte tail[2 * block_bytes]{};
    if (remaining) std::memcpy(tail, bytes.data() + blocks * block_bytes, remaining);
    tail[remaining] = std::byte{0x80};
    const auto padding_blocks = remaining < 56 ? std::size_t{1} : std::size_t{2};
    const auto tail_bytes = padding_blocks * block_bytes;
    const auto bits = static_cast<std::uint64_t>(bytes.size()) * 8;
    for (std::size_t i = 0; i < 8; ++i)
        tail[tail_bytes - 1 - i] = static_cast<std::byte>((bits >> (i * 8)) & 0xff);
    compress(state, tail, padding_blocks);

    constexpr char hex[] = "0123456789abcdef";
    std::string result(64, '0');
    for (std::size_t i = 0; i < state.size(); ++i)
        for (std::size_t j = 0; j < 8; ++j)
            result[i * 8 + j] = hex[(state[i] >> (28 - j * 4)) & 0xf];
    return result;
}
} // namespace poima
