// SPDX-License-Identifier: Apache-2.0

// The geometry attachment is RG32_UINT or RGBA32_UINT. One word holds the two
// signed octahedral coordinates, one holds reciprocal clip W, and the optional
// remaining words retain the exact floating-point motion bit patterns.
uint pack_deferred_normal(float2 oct) {
    const int2 quantized = (int2)round(clamp(oct, -1, 1) * 32767);
    return (asuint(quantized.x) & 0xffffu) | (asuint(quantized.y) << 16u);
}
float2 unpack_deferred_normal(uint packed) {
    const int2 signed_oct = int2(asint(packed << 16u), asint(packed)) >> 16;
    return float2(signed_oct) * (1.0 / 32767);
}
