# Puente JNI hacia llama.cpp para modelos GGUF (Ternary Bonsai 2 2B).
# Este archivo y llama_jni.cpp son idénticos en el prototipo y en LLMBenchCollector; cada app pasa el
# nombre de su clase Kotlin en EDGE_LLAMA_JNI_CLASS desde app/build.gradle.kts.
cmake_minimum_required(VERSION 3.22.1)
project(edge_llama C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT EDGE_LLAMA_JNI_CLASS)
    message(FATAL_ERROR "Define EDGE_LLAMA_JNI_CLASS (p. ej. com/ejemplo/LlamaCpp) en externalNativeBuild.cmake.arguments")
endif()

# Fork de PrismML: corre los tres empaquetados de Ternary Bonsai (Q2_0, PQ2_0, PTQ1_0) y su rotación de
# Hadamard. llama.cpp upstream solo acepta Q2_0. Versión fijada para que las mediciones sean reproducibles.
set(EDGE_LLAMA_TAG "prism-b10777-e3de715")
set(EDGE_LLAMA_SHA256 "1a045cfdda74f8845d4173815d0ef57909580af3b85116ef43466dadb61f1857")

# Solo la biblioteca: sin herramientas, servidor, pruebas ni descargas en tiempo de ejecución.
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_COMMON OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_APP OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_UI OFF CACHE BOOL "" FORCE)
set(LLAMA_OPENSSL OFF CACHE BOOL "" FORCE)
set(GGML_NATIVE OFF CACHE BOOL "" FORCE)
set(GGML_OPENMP OFF CACHE BOOL "" FORCE)
# Arquitectura de los kernels ARM. Por defecto ARMv8.2 con dotprod/fp16; quien compila puede pasar
# -DEDGE_GGML_ARM_ARCH=armv8-a para CPU ARMv8.0 sin dotprod (Cortex-A53, SM6225): más lento, pero sin SIGILL.
if(NOT EDGE_GGML_ARM_ARCH)
    set(EDGE_GGML_ARM_ARCH "armv8.2-a+dotprod+fp16")
endif()
if(ANDROID_ABI STREQUAL "arm64-v8a")
    # Producto punto int8 (Cortex-A55/A75 en adelante): lo usan los kernels Q2_0/PQ2_0/PTQ1_0 de ARM.
    # Un CPU ARMv8.0 sin dotprod cerraría la app con SIGILL al cargar el modelo compilado para ARMv8.2.
    set(GGML_CPU_ARM_ARCH "${EDGE_GGML_ARM_ARCH}" CACHE STRING "" FORCE)
endif()

if(EDGE_LLAMA_SOURCE_DIR)
    # Compilación sin internet: -DEDGE_LLAMA_SOURCE_DIR=<carpeta con el fork descomprimido>
    add_subdirectory(${EDGE_LLAMA_SOURCE_DIR} llama-build)
    set(llama_SOURCE_DIR ${EDGE_LLAMA_SOURCE_DIR})
else()
    include(FetchContent)
    FetchContent_Declare(
        llama
        URL https://github.com/PrismML-Eng/llama.cpp/archive/refs/tags/${EDGE_LLAMA_TAG}.tar.gz
        URL_HASH SHA256=${EDGE_LLAMA_SHA256}
    )
    FetchContent_MakeAvailable(llama)
endif()

add_library(edge_llama SHARED llama_jni.cpp)
target_compile_definitions(edge_llama PRIVATE EDGE_LLAMA_JNI_CLASS="${EDGE_LLAMA_JNI_CLASS}")
# llama-grammar.h (API interna) para el avance rápido del texto forzado; fijada por EDGE_LLAMA_TAG.
target_include_directories(edge_llama PRIVATE ${llama_SOURCE_DIR}/src)
target_link_libraries(edge_llama PRIVATE llama android log)
