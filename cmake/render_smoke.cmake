# SPDX-License-Identifier: Apache-2.0
include(FetchContent)
include("${CMAKE_CURRENT_LIST_DIR}/spirv_validation.cmake")
set(NVRHI_WITH_VULKAN ON CACHE BOOL "" FORCE)
set(NVRHI_WITH_DX11 OFF CACHE BOOL "" FORCE)
set(NVRHI_WITH_DX12 OFF CACHE BOOL "" FORCE)
set(NVRHI_WITH_NVAPI OFF CACHE BOOL "" FORCE)
set(NVRHI_WITH_RTXMU OFF CACHE BOOL "" FORCE)
set(NVRHI_WITH_AFTERMATH OFF CACHE BOOL "" FORCE)
set(NVRHI_WITH_VALIDATION ON CACHE BOOL "" FORCE)
set(NVRHI_BUILD_SHARED OFF CACHE BOOL "" FORCE)
set(NVRHI_INSTALL OFF CACHE BOOL "" FORCE)
set(NVRHI_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(NVRHI_FETCH_VULKAN_HEADERS OFF CACHE BOOL "" FORCE)
FetchContent_Declare(nvrhi
    URL https://codeload.github.com/NVIDIA-RTX/NVRHI/tar.gz/d0c8e30d5f8d58c3b838b06aa1d8d0a912bea076
    URL_HASH SHA256=2f62a5115ff8a11384b0d10c336b97aad73a78175addc11ca94c385eff94a452
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(nvrhi)
include("${CMAKE_CURRENT_LIST_DIR}/nvrhi_vulkan_barriers.cmake")
poima_batch_nvrhi_vulkan_barriers()
include("${CMAKE_CURRENT_LIST_DIR}/nvrhi_vulkan_pipeline_cache.cmake")
poima_expose_nvrhi_vulkan_pipeline_cache()
poima_trace_nvrhi_vulkan_pipeline(compute 4cb17c59546f86084a7ff2227e0bf644559eb1335c6abaf088024744eebcebf0)
poima_trace_nvrhi_vulkan_pipeline(graphics f684ea661ec469b5a7d8d60696d1ab2260a33d40b2ddedb3b8d0c0f01b25eb3c)

set(SDL_SHARED OFF CACHE BOOL "" FORCE)
set(SDL_STATIC ON CACHE BOOL "" FORCE)
set(SDL_INSTALL OFF CACHE BOOL "" FORCE)
set(SDL_TESTS OFF CACHE BOOL "" FORCE)
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
set(SDL_EXAMPLES OFF CACHE BOOL "" FORCE)
set(SDL_AUDIO ${POIMA_ENABLE_AUDIO} CACHE BOOL "" FORCE)
set(SDL_GPU OFF CACHE BOOL "" FORCE)
set(SDL_RENDER OFF CACHE BOOL "" FORCE)
set(SDL_OPENGL OFF CACHE BOOL "" FORCE)
set(SDL_OPENGLES OFF CACHE BOOL "" FORCE)
set(SDL_DIRECTX OFF CACHE BOOL "" FORCE)
set(SDL_VULKAN ON CACHE BOOL "" FORCE)
FetchContent_Declare(sdl3
    URL https://github.com/libsdl-org/SDL/releases/download/release-3.4.16/SDL3-3.4.16.tar.gz
    URL_HASH SHA256=7322236cd12090c3eb40b9728be4d49c76f66ad17d04369584d4ecad5cf77c68
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(sdl3)

find_program(POIMA_DXC NAMES dxc
    HINTS "${CMAKE_SOURCE_DIR}/.cache/toolchains/dxc-v1.8.2505.1/bin"
    DOC "Host DXC executable with SPIR-V support" REQUIRED NO_CMAKE_FIND_ROOT_PATH)
file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/generated/poima")
option(POIMA_WATER_RAY_PROBE "Build sparse GPU water ray diagnostics" OFF)
set(poima_water_ray_shader)
if(POIMA_WATER_RAY_PROBE)
    set(poima_water_ray_shader water_ray_probe)
    set_property(SOURCE src/render_smoke.cpp src/world_schema.cpp APPEND PROPERTY COMPILE_DEFINITIONS POIMA_WATER_RAY_PROBE=1)
endif()
foreach(shader_target ${poima_water_ray_shader} smoke scene scene_products scene_deferred scene_deferred_color deferred_lighting deferred_lighting_ao deferred_lighting_color deferred_lighting_color_ao
        deferred_lighting_reflection deferred_lighting_ao_reflection
        deferred_lighting_color_reflection deferred_lighting_color_ao_reflection
        deferred_lighting_donor deferred_lighting_ao_donor deferred_lighting_color_donor deferred_lighting_color_ao_donor
        deferred_lighting_reflection_donor deferred_lighting_ao_reflection_donor
        deferred_lighting_color_reflection_donor deferred_lighting_color_ao_reflection_donor
        screen_diffuse_bounce screen_diffuse_bounce_half screen_diffuse_bounce_resolve
        screen_reflections depth_of_field height_fog height_fog_clouds height_fog_aerial height_fog_water height_fog_water_aerial height_fog_water_bed height_fog_water_bed_aerial aerial_perspective auto_exposure
        ambient_occlusion ambient_occlusion_filter scene_output scene_output_ao scene_output_products scene_output_bloom scene_output_products_bloom scene_output_grade scene_output_grade_bloom
        scene_output_exposure scene_output_bloom_exposure scene_output_grade_exposure scene_output_grade_bloom_exposure
        scene_output_aces2 scene_output_bloom_aces2 scene_output_grade_aces2 scene_output_grade_bloom_aces2
        scene_output_exposure_aces2 scene_output_bloom_exposure_aces2 scene_output_grade_exposure_aces2 scene_output_grade_bloom_exposure_aces2
        displacement_control displacement_control_products displacement_camera displacement_camera_products displacement_shadow
        spatial_aa bloom viewmodel_composite viewmodel_resolve sky sky_atmosphere sky_orbital sky_clouds atmosphere_density atmosphere_sky_view cloud_noise cloud_view cloud_view_prefix cloud_shadow
        shadow skinning gpu_visibility cluster_lights temporal_inputs temporal_composed_inputs temporal_sprite_inputs temporal_composed_sprite_inputs editor_overlay game_ui particle_sprite particle_sprite_temporal
        particle_sprite_water particle_sprite_temporal_water particle_sprite_spot particle_sprite_temporal_spot
        scene_colors scene_products_colors scene_deferred_colors scene_deferred_color_colors shadow_colors
        displacement_control_colors displacement_control_products_colors displacement_camera_colors
        displacement_camera_products_colors displacement_shadow_colors)
string(REGEX REPLACE "_colors$" "" shader "${shader_target}")
if(shader MATCHES "^displacement_control(_products)?$")
    set(shader_stages vs hs)
elseif(shader MATCHES "^particle_sprite.*_spot$")
    set(shader_stages vs)
elseif(shader MATCHES "^displacement_")
    set(shader_stages ds)
elseif(shader MATCHES "^(skinning|gpu_visibility|cluster_lights|temporal(_composed)?(_sprite)?_inputs|deferred_lighting.*|ambient_occlusion.*|screen_diffuse_bounce.*|screen_reflections|depth_of_field|height_fog.*|water_ray_probe|aerial_perspective|auto_exposure|atmosphere_density|atmosphere_sky_view|cloud_(noise|view|view_prefix|shadow))$")
    set(shader_stages cs)
elseif(shader MATCHES "^(scene_output_grade|spatial_aa)" OR shader MATCHES "^scene_output.*_(exposure|aces2)$" OR shader MATCHES "^sky_(atmosphere|orbital|clouds)$" OR shader MATCHES "^particle_sprite.*_water$")
    set(shader_stages ps)
else()
    set(shader_stages vs ps)
endif()
foreach(stage IN LISTS shader_stages)
    if(stage STREQUAL "vs")
        set(entry vertex_main)
    elseif(stage STREQUAL "cs")
        set(entry compute_main)
    else()
        set(entry pixel_main)
    endif()
    if(shader STREQUAL "shadow")
        if(stage STREQUAL "vs")
            set(entry shadow_vertex_main)
        else()
            set(entry shadow_pixel_main)
        endif()
    endif()
    set(shader_source "${CMAKE_SOURCE_DIR}/shaders/${shader}.hlsl")
    set(shader_defines)
    if(shader_target MATCHES "_colors$")
        list(APPEND shader_defines -DPOIMA_VERTEX_COLOR=1)
    endif()
    if(shader MATCHES "^displacement_")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/scene.hlsl")
        list(APPEND shader_defines -DPOIMA_DISPLACEMENT=1)
        if(shader MATCHES "_products$")
            list(APPEND shader_defines -DPOIMA_SCENE_PRODUCTS=1)
        endif()
        if(stage STREQUAL "vs")
            set(entry displacement_vertex_main)
        elseif(stage STREQUAL "hs")
            set(entry displacement_hull_main)
        elseif(shader STREQUAL "displacement_shadow")
            set(entry displacement_shadow_main)
        else()
            set(entry displacement_camera_main)
        endif()
    elseif(shader MATCHES "^deferred_lighting")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/deferred_lighting.hlsl")
        if(NOT shader MATCHES "_color")
            list(APPEND shader_defines -DPOIMA_SCENE_PRODUCTS=1)
        endif()
        if(shader MATCHES "_ao(_reflection)?(_donor)?$")
            list(APPEND shader_defines -DPOIMA_AMBIENT_OCCLUSION=1)
        endif()
        if(shader MATCHES "_reflection(_donor)?$")
            list(APPEND shader_defines -DPOIMA_REFLECTION_ROUGHNESS=1)
        endif()
        if(shader MATCHES "_donor$")
            list(APPEND shader_defines -DPOIMA_DIFFUSE_DONOR=1)
        endif()
    elseif(shader MATCHES "^screen_diffuse_bounce_(half|resolve)$")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/screen_diffuse_bounce.hlsl")
        if(shader STREQUAL "screen_diffuse_bounce_half")
            list(APPEND shader_defines -DPOIMA_DIFFUSE_HALF_GATHER=1)
        else()
            list(APPEND shader_defines -DPOIMA_DIFFUSE_HALF_RESOLVE=1)
        endif()
    elseif(shader MATCHES "^scene_output")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/scene_output.hlsl")
        string(REGEX REPLACE "_aces2$" "" output_variant "${shader}")
        if(shader MATCHES "_aces2$")
            list(APPEND shader_defines -DPOIMA_ACES2_SDR=1)
        endif()
        if(output_variant MATCHES "_products" OR output_variant STREQUAL "scene_output_ao")
            list(APPEND shader_defines -DPOIMA_SCENE_PRODUCTS=1)
        endif()
        if(shader STREQUAL "scene_output_ao")
            list(APPEND shader_defines -DPOIMA_AMBIENT_OCCLUSION=1)
        endif()
        if(output_variant MATCHES "_bloom(_exposure)?$")
            list(APPEND shader_defines -DPOIMA_BLOOM=1)
        endif()
        if(shader MATCHES "_grade")
            list(APPEND shader_defines -DPOIMA_OUTPUT_GRADE=1)
        endif()
        if(output_variant MATCHES "_exposure$")
            list(APPEND shader_defines -DPOIMA_AUTO_EXPOSURE=1)
        endif()
    elseif(shader MATCHES "^scene_deferred")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/scene.hlsl")
        list(APPEND shader_defines -DPOIMA_SCENE_DEFERRED=1)
        if(shader STREQUAL "scene_deferred")
            list(APPEND shader_defines -DPOIMA_SCENE_PRODUCTS=1)
        endif()
    elseif(shader STREQUAL "scene_products")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/scene.hlsl")
        list(APPEND shader_defines -DPOIMA_SCENE_PRODUCTS=1)
    elseif(shader MATCHES "^sky_(atmosphere|orbital|clouds)$")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/sky.hlsl")
        list(APPEND shader_defines -DPOIMA_ATMOSPHERE_SKY=1)
        if(shader STREQUAL "sky_clouds")
            list(APPEND shader_defines -DPOIMA_VOLUMETRIC_CLOUDS=1)
        elseif(shader STREQUAL "sky_orbital")
            list(APPEND shader_defines -DPOIMA_ORBITAL_ATMOSPHERE=1)
        endif()
    elseif(shader STREQUAL "cloud_view_prefix")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/cloud_view.hlsl")
        list(APPEND shader_defines -DPOIMA_CLOUD_DEPTH_PREFIX=1)
    elseif(shader MATCHES "^height_fog_.+$")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/height_fog.hlsl")
        if(shader STREQUAL "height_fog_clouds")
            list(APPEND shader_defines -DPOIMA_OPAQUE_CLOUDS=1)
        endif()
        if(shader MATCHES "_aerial$")
            list(APPEND shader_defines -DPOIMA_AERIAL_PERSPECTIVE=1)
        endif()
        if(shader MATCHES "^height_fog_water_bed")
            list(APPEND shader_defines -DPOIMA_WATER_FOAM_BED=1)
        endif()
        if(shader MATCHES "^height_fog_water")
            list(APPEND shader_defines -DPOIMA_WATER_OPTICS=1)
        endif()
    endif()
    if(shader MATCHES "^particle_sprite.*_water$")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/particle_sprite.hlsl")
        list(APPEND shader_defines -DPOIMA_PARTICLE_SPRITE_WATER=1)
        if(shader MATCHES "_temporal_")
            list(APPEND shader_defines -DPOIMA_PARTICLE_SPRITE_TEMPORAL=1)
        endif()
    endif()
    if(shader MATCHES "^particle_sprite.*_spot$")
        set(shader_source "${CMAKE_SOURCE_DIR}/shaders/particle_sprite.hlsl")
        list(APPEND shader_defines -DPOIMA_PARTICLE_SPRITE_SPOT=1)
        if(shader MATCHES "_temporal_")
            list(APPEND shader_defines -DPOIMA_PARTICLE_SPRITE_TEMPORAL=1)
        endif()
    endif()
    set(shader_dependencies "${shader_source}")
    if(shader MATCHES "^particle_sprite.*_spot$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/sprite_spotlight.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/scene_frame.hlsli" "${CMAKE_SOURCE_DIR}/shaders/water_constants.hlsli")
    endif()
    if(shader MATCHES "^displacement_")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/material_displacement.hlsli")
    endif()
    if(shader MATCHES "^scene_output")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/tone_mapping.hlsli")
        if(shader MATCHES "_aces2$")
            list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/aces2_sdr.hlsli")
        endif()
    endif()
    if(shader MATCHES "^deferred_lighting")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/screen_contact_shadows.hlsli")
    endif()
    if(shader STREQUAL "shadow")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/scene.hlsl")
    endif()
    if(shader MATCHES "^(scene|scene_products|scene_deferred.*|shadow|displacement_.*)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/water_ripple_normal.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/foliage_motion.hlsli" "${CMAKE_SOURCE_DIR}/shaders/surface_layer.hlsli")
    endif()
    if(shader MATCHES "^(ambient_occlusion.*|deferred_lighting.*|scene_deferred.*|scene|scene_products|shadow|displacement_.*|cluster_lights|temporal(_composed)?(_sprite)?_inputs|sky(_atmosphere|_orbital|_clouds)?|screen_diffuse_bounce.*|screen_reflections|height_fog.*|water_ray_probe|aerial_perspective|cloud_view(_prefix)?|particle_sprite.*_water)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/scene_frame.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_constants.hlsli")
    endif()
    if(shader MATCHES "^(sky_atmosphere|sky_orbital|sky_clouds|atmosphere_density|atmosphere_sky_view|aerial_perspective|cloud_view(_prefix)?|height_fog_clouds)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/atmosphere_lookup.hlsli")
    endif()
    if(shader MATCHES "^(aerial_perspective|height_fog.*_aerial)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/aerial_perspective_lookup.hlsli")
    endif()
    if(shader MATCHES "^(height_fog.*|water_ray_probe|particle_sprite.*_water)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/world_media_view.hlsli")
    endif()
    if(shader MATCHES "^(height_fog_water|water_ray_probe|particle_sprite.*_water)")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/water_optics.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_atmosphere_reflection.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/atmosphere_lookup.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_reservoirs.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_sheets.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_swell_variation.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_bed.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_shore_trace.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_refraction.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_shore_foam.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_sun_shafts.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/scene_shadow_filter.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_ripple_normal.hlsli")
    endif()
    if(shader MATCHES "^cloud_view(_prefix)?$" OR shader STREQUAL "height_fog_clouds")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/cloud_view_interval.hlsli")
    endif()
    if(shader STREQUAL "height_fog_clouds")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/cloud_opaque_lookup.hlsli")
    endif()
    if(shader MATCHES "^cloud_(view(_prefix)?|shadow)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/cloud_density.hlsli")
    endif()
    if(shader MATCHES "^(deferred_lighting.*|scene_deferred.*|scene|scene_products|shadow|temporal(_composed)?(_sprite)?_inputs)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/scene_correspondence.hlsli")
    endif()
    if(shader MATCHES "^temporal_.+_inputs$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/temporal_inputs.hlsl")
    endif()
    if(shader MATCHES "^(ambient_occlusion.*|deferred_lighting.*|scene_deferred.*|scene|scene_products|shadow)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/scene_lighting.hlsli" "${CMAKE_SOURCE_DIR}/shaders/scene_surface.hlsli" "${CMAKE_SOURCE_DIR}/shaders/environment_ibl.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/scene_shadow_filter.hlsli" "${CMAKE_SOURCE_DIR}/shaders/water_caustics.hlsli"
            "${CMAKE_SOURCE_DIR}/shaders/water_bed.hlsli")
    endif()
    if(shader MATCHES "^(scene_deferred.*|deferred_lighting.*|ambient_occlusion.*|screen_diffuse_bounce.*)$")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/deferred_geometry.hlsli")
    endif()
    if(shader STREQUAL "particle_sprite_temporal")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/particle_sprite.hlsl")
    endif()
    if(shader STREQUAL "screen_reflections")
        list(APPEND shader_dependencies "${CMAKE_SOURCE_DIR}/shaders/environment_ibl.hlsli")
    endif()
    set(header "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/${shader_target}_${stage}.hpp")
    list(APPEND poima_shader_modules "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/${shader_target}_${stage}.spv")
    add_custom_command(OUTPUT "${header}"
        BYPRODUCTS "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/${shader_target}_${stage}.spv"
        COMMAND "${POIMA_DXC}" ${shader_defines} -spirv -T "${stage}_6_0" -E "${entry}"
            -fspv-target-env=vulkan1.3 -fvk-use-dx-layout
            -fvk-b-shift 256 0 -fvk-t-shift 0 0 -fvk-s-shift 128 0 -fvk-u-shift 384 0
            -Fo "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/${shader_target}_${stage}.spv"
            -Fh "${header}" -Vn "poima_${shader_target}_${stage}"
            "${shader_source}"
        DEPENDS ${shader_dependencies}
        VERBATIM)
    target_sources(poima_core PRIVATE "${header}")
endforeach()
endforeach()
set(poima_shader_manifest "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/pipeline_cache_shader_modules.cmake")
set(poima_shader_identity "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/pipeline_cache_shader_identity.hpp")
file(GENERATE OUTPUT "${poima_shader_manifest}" CONTENT "set(shader_modules [=[${poima_shader_modules}]=])\n")
add_custom_command(OUTPUT "${poima_shader_identity}"
    COMMAND "${CMAKE_COMMAND}" "-DINPUT=${poima_shader_manifest}" "-DOUTPUT=${poima_shader_identity}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/pipeline_cache_shader_identity.cmake"
    DEPENDS ${poima_shader_modules} "${poima_shader_manifest}" cmake/pipeline_cache_shader_identity.cmake VERBATIM)
target_sources(poima_core PRIVATE "${poima_shader_identity}" src/render_vulkan_pipeline_cache.cpp)
set(poima_startup_wordmark "${CMAKE_CURRENT_BINARY_DIR}/generated/poima/startup_wordmark.hpp")
set(poima_startup_png "${CMAKE_CURRENT_SOURCE_DIR}/desktop/Poima.Launcher/Poima.png")
add_custom_command(OUTPUT "${poima_startup_wordmark}"
    COMMAND "${CMAKE_COMMAND}" "-DINPUT=${poima_startup_png}" "-DOUTPUT=${poima_startup_wordmark}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/embed_startup_wordmark.cmake"
    DEPENDS "${poima_startup_png}" cmake/embed_startup_wordmark.cmake VERBATIM)
target_sources(poima_core PRIVATE
    src/render_smoke.cpp src/render_readback.cpp src/render_screen_reflections.cpp src/render_depth_of_field.cpp src/render_height_fog.cpp src/render_viewmodel.cpp src/render_hdr_effects.cpp
    src/render_vulkan_instance.cpp src/render_vulkan_frame.cpp src/render_vulkan_barriers.cpp src/render_deferred_lighting.cpp
    src/render_screen_diffuse_bounce.cpp
    src/player_window.cpp src/gamepad_sdl.cpp
    src/render_ui.cpp src/render_environment_ibl.cpp src/render_ambient_occlusion.cpp
    src/render_shadows.cpp src/render_displacement.cpp src/render_scene_assets.cpp src/render_light_clusters.cpp src/render_sky.cpp src/render_sky_clouds.cpp
    src/render_auto_exposure.cpp
    src/render_skinning.cpp src/render_gpu_visibility.cpp src/render_spatial_aa.cpp src/render_scene_output.cpp src/render_temporal_inputs.cpp src/render_sprite_targets.cpp
    "${poima_startup_wordmark}")
target_link_libraries(poima_core PRIVATE nvrhi nvrhi_vk SDL3::SDL3-static)
target_compile_definitions(poima_core PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN)

install(FILES "${nvrhi_SOURCE_DIR}/LICENSE.txt" DESTINATION share/poima/licenses/NVRHI)
install(FILES docs/branding/Playball-OFL.txt DESTINATION share/poima/licenses/Playball)
include("${CMAKE_CURRENT_LIST_DIR}/sdl_notices.cmake")
poima_install_sdl_notices("${sdl3_SOURCE_DIR}")

if(POIMA_BUILD_TESTS)
    add_executable(poima-gamepad-sdl-test tests/gamepad_sdl.cpp src/gamepad_sdl.cpp src/input_profile.cpp src/player.cpp)
else()
    add_executable(poima-gamepad-sdl-test EXCLUDE_FROM_ALL tests/gamepad_sdl.cpp src/gamepad_sdl.cpp src/input_profile.cpp src/player.cpp)
endif()
target_compile_features(poima-gamepad-sdl-test PRIVATE cxx_std_20)
target_include_directories(poima-gamepad-sdl-test PRIVATE "${CMAKE_SOURCE_DIR}/include")
target_link_libraries(poima-gamepad-sdl-test PRIVATE SDL3::SDL3-static)
target_include_directories(poima-gamepad-sdl-test SYSTEM PRIVATE "${CMAKE_SOURCE_DIR}/third_party")
if(POIMA_BUILD_TESTS)
    add_test(NAME gamepad_sdl COMMAND poima-gamepad-sdl-test)
endif()

if(POIMA_BUILD_TESTS)
    add_executable(poima-vulkan-pipeline-cache-file-test tests/vulkan_pipeline_cache_file.cpp)
    target_compile_features(poima-vulkan-pipeline-cache-file-test PRIVATE cxx_std_20)
    target_include_directories(poima-vulkan-pipeline-cache-file-test PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src")
    target_link_libraries(poima-vulkan-pipeline-cache-file-test PRIVATE poima_core)
    add_test(NAME vulkan_pipeline_cache_file COMMAND poima-vulkan-pipeline-cache-file-test)

    add_executable(poima-vulkan-pipeline-cache-lifecycle-test tests/vulkan_pipeline_cache_lifecycle.cpp)
    target_compile_features(poima-vulkan-pipeline-cache-lifecycle-test PRIVATE cxx_std_20)
    target_include_directories(poima-vulkan-pipeline-cache-lifecycle-test PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src")
    target_link_libraries(poima-vulkan-pipeline-cache-lifecycle-test PRIVATE poima_core Vulkan::Headers)
    add_test(NAME vulkan_pipeline_cache_lifecycle COMMAND poima-vulkan-pipeline-cache-lifecycle-test
        "${CMAKE_CURRENT_BINARY_DIR}/vulkan-pipeline-cache-lifecycle-fixture")
endif()
