# SPDX-License-Identifier: Apache-2.0

function(poima_expose_nvrhi_vulkan_pipeline_cache)
    set(relative "src/vulkan/vulkan-device.cpp")
    set(original "${nvrhi_SOURCE_DIR}/${relative}")
    file(SHA256 "${original}" digest)
    if(NOT digest STREQUAL "34340f97c327234a1dc6f02c0c1a7febb17243393640b26e8ffb2129a01c0ef7")
        message(FATAL_ERROR "Review pipeline-cache ownership against the new NVRHI source.")
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${original}")
    file(READ "${original}" source)
    string(REPLACE "        case ObjectTypes::VK_Device:\n" [=[
        case ::poima::pipeline_cache_native_object:
            return Object(static_cast<VkPipelineCache>(m_Context.pipelineCache));
        case ObjectTypes::VK_Device:
]=] adapted_source "${source}")
    if(adapted_source STREQUAL source)
        message(FATAL_ERROR "Cannot expose the pinned NVRHI Vulkan cache handle.")
    endif()
    get_target_property(sources nvrhi_vk SOURCES)
    if(NOT relative IN_LIST sources)
        message(FATAL_ERROR "The pinned NVRHI target is missing its Vulkan device source.")
    endif()
    list(REMOVE_ITEM sources "${relative}")
    set(adapted "${CMAKE_CURRENT_BINARY_DIR}/generated/nvrhi/vulkan-device.cpp")
    file(CONFIGURE OUTPUT "${adapted}"
        CONTENT "#include \"render_vulkan_pipeline_cache_object.hpp\"\n${adapted_source}"
        @ONLY NEWLINE_STYLE UNIX)
    set_source_files_properties("${adapted}" TARGET_DIRECTORY nvrhi_vk PROPERTIES
        INCLUDE_DIRECTORIES "${nvrhi_SOURCE_DIR}/src/vulkan;${CMAKE_CURRENT_SOURCE_DIR}/src")
    set_property(TARGET nvrhi_vk PROPERTY SOURCES "${sources};${adapted}")
endfunction()

function(poima_trace_nvrhi_vulkan_pipeline kind digest)
    set(relative "src/vulkan/vulkan-${kind}.cpp")
    set(original "${nvrhi_SOURCE_DIR}/${relative}")
    file(SHA256 "${original}" actual)
    if(NOT actual STREQUAL digest)
        message(FATAL_ERROR "Review pipeline-creation timing against the new NVRHI source.")
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${original}")
    file(READ "${original}" source)
    string(REGEX REPLACE "(        res = m_Context.device.create(Compute|Graphics)Pipelines\\([^;]*&pso->pipeline\\));"
        "        res = ::poima::trace_vulkan_pipeline_creation(\"${kind}\",pipelineInfo,[&] {\n            return m_Context.device.create\\2Pipelines(m_Context.pipelineCache,1,&pipelineInfo,\n                m_Context.allocationCallbacks,&pso->pipeline);\n        });"
        adapted_source "${source}")
    if(adapted_source STREQUAL source)
        message(FATAL_ERROR "Cannot time native Vulkan ${kind} pipeline creation.")
    endif()
    get_target_property(sources nvrhi_vk SOURCES)
    if(NOT relative IN_LIST sources)
        message(FATAL_ERROR "The pinned NVRHI target is missing its Vulkan ${kind} source.")
    endif()
    list(REMOVE_ITEM sources "${relative}")
    set(adapted "${CMAKE_CURRENT_BINARY_DIR}/generated/nvrhi/vulkan-${kind}.cpp")
    file(CONFIGURE OUTPUT "${adapted}"
        CONTENT "#include \"render_vulkan_pipeline_trace.hpp\"\n${adapted_source}"
        @ONLY NEWLINE_STYLE UNIX)
    set_source_files_properties("${adapted}" TARGET_DIRECTORY nvrhi_vk PROPERTIES
        INCLUDE_DIRECTORIES "${nvrhi_SOURCE_DIR}/src/vulkan;${CMAKE_CURRENT_SOURCE_DIR}/src")
    set_property(TARGET nvrhi_vk PROPERTY SOURCES "${sources};${adapted}")
endfunction()
