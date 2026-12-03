// SPDX-License-Identifier: Apache-2.0
#ifndef POIMA_CLOUD_VIEW_INTERVAL_HLSLI
#define POIMA_CLOUD_VIEW_INTERVAL_HLSLI

static const float cloud_max_distance = 48.0;
static const uint cloud_view_steps = 24;

// Inputs and the result use kilometres along the camera ray.
float2 cloud_layer_interval(float origin_y, float ray_up, float2 layer) {
    const float bottom = layer.x;
    const float top = bottom + layer.y;
    if (abs(ray_up) <= 1e-5) {
        return origin_y > bottom && origin_y < top ? float2(0.0, cloud_max_distance) : 0.0;
    }
    const float2 ends = (float2(bottom, top) - origin_y) / ray_up;
    return float2(max(0.0, min(ends.x, ends.y)), min(max(ends.x, ends.y), cloud_max_distance));
}

float2 cloud_visible_interval(float origin_y, float ray_up, float2 layer) {
    float2 interval = cloud_layer_interval(origin_y, ray_up, layer);
    interval.y = min(interval.y, atmosphere_distance_to_boundary(clamp(origin_y, 0.0, 20.0), ray_up));
    return interval;
}

#endif
