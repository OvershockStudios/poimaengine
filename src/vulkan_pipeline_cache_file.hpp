// SPDX-License-Identifier: Apache-2.0
#pragma once

#include "poima/assets.hpp"

#include <array>
#include <filesystem>
#include <fstream>
#include <optional>
#include <string_view>

namespace poima::vulkan_cache_file {
inline constexpr std::size_t max_payload=16u*1024u*1024u;
inline constexpr std::string_view magic="POIMA-VULKAN-PSO-1\n";
inline constexpr std::size_t hash_size=64;
inline constexpr auto envelope_bytes=magic.size()+2*hash_size;

struct Adapter {
    std::uint32_t vendor,device,driver,api;
    std::array<std::uint8_t,16> uuid;
};

inline std::string digest(std::string_view bytes) {
    return sha256(std::as_bytes(std::span(bytes)));
}

inline std::string key(const Adapter& adapter,std::string_view build,std::string_view shader_identity) {
    const auto uuid=std::string_view(reinterpret_cast<const char*>(adapter.uuid.data()),adapter.uuid.size());
    return digest(std::string(magic)+std::to_string(adapter.vendor)+":"+std::to_string(adapter.device)+":"+
        std::to_string(adapter.driver)+":"+std::to_string(adapter.api)+":"+std::string(uuid)+":"+
        std::string(build)+":"+std::string(shader_identity));
}

inline bool compatible(std::string_view payload,const Adapter& adapter) noexcept {
    constexpr std::size_t vk_header_v1_bytes=32;
    if (payload.size()<=vk_header_v1_bytes || payload.size()>max_payload) return false;
    const auto le32=[&](std::size_t index) {
        std::uint32_t value=0;
        for (std::size_t i=0;i<4;++i) value|=std::uint32_t{static_cast<unsigned char>(payload[index+i])}<<(8*i);
        return value;
    };
    const auto header_size=le32(0);
    if (header_size<vk_header_v1_bytes || header_size>=payload.size() || le32(4)!=1 ||
        le32(8)!=adapter.vendor || le32(12)!=adapter.device) return false;
    return payload.substr(16,adapter.uuid.size())==std::string_view(
        reinterpret_cast<const char*>(adapter.uuid.data()),adapter.uuid.size());
}

inline std::optional<std::string_view> unpack(std::string_view file,std::string_view key,const Adapter& adapter) {
    if (key.size()!=hash_size || !file.starts_with(magic) || file.size()<=envelope_bytes ||
        file.size()>envelope_bytes+max_payload || file.substr(magic.size(),hash_size)!=key) return {};
    const auto payload=file.substr(envelope_bytes);
    if (!compatible(payload,adapter) || digest(payload)!=file.substr(magic.size()+hash_size,hash_size)) return {};
    return payload;
}

inline std::string pack(std::string_view data,std::string_view key) {
    auto file=std::string(magic)+std::string(key)+digest(data);
    file.append(data);
    return file;
}

inline std::string read(const std::filesystem::path& path) {
    if (!std::filesystem::is_regular_file(std::filesystem::symlink_status(path))) return {};
    const auto size=std::filesystem::file_size(path);
    if (size<=envelope_bytes || size>envelope_bytes+max_payload) return {};
    std::ifstream input(path,std::ios::binary);
    std::string bytes(static_cast<std::size_t>(size),'\0');
    if (!input.read(bytes.data(),static_cast<std::streamsize>(bytes.size())) || input.peek()!=std::char_traits<char>::eof()) return {};
    return bytes;
}
}
