#!/usr/bin/env bash
# Compila el programa qwen-tts de qwentts.cpp para arm64-v8a con el NDK (AR4c, PLAN-audio-qwen-android.md).
# Solo para la prueba de viabilidad de D2: el runtime no entra en la app ni en el producto.
#
# Uso: tools/compilar_qwentts_android.sh <directorio de trabajo fuera del repositorio>
# Requiere el SDK de Android con el NDK 26.1.10909125 y CMake 3.22.1 (los mismos de la app).
set -euo pipefail

WORK="${1:?Indique un directorio de trabajo fuera del repositorio}"
QWENTTS_COMMIT=5916bf7c79dbb4e66fc059cdc507a79a23a28bb4   # ggml del submódulo: cc5df49a
SDK="${ANDROID_HOME:-${LOCALAPPDATA:-$HOME}/Android/Sdk}"
NDK="$SDK/ndk/26.1.10909125"
CMAKE_BIN="$SDK/cmake/3.22.1/bin"

mkdir -p "$WORK"
if [ ! -d "$WORK/src" ]; then
    git clone https://github.com/ServeurpersoCom/qwentts.cpp.git "$WORK/src"
fi
git -C "$WORK/src" checkout --quiet "$QWENTTS_COMMIT"
git -C "$WORK/src" submodule update --init --recursive

# Mismos ajustes de ggml que el llama.cpp de la app (app/src/main/cpp/CMakeLists.txt).
"$CMAKE_BIN/cmake" -S "$WORK/src" -B "$WORK/build-android" -G Ninja \
    -DCMAKE_MAKE_PROGRAM="$CMAKE_BIN/ninja" \
    -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-31 -DCMAKE_BUILD_TYPE=Release \
    -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DGGML_CPU_ARM_ARCH=armv8.2-a+dotprod+fp16 -DGGML_BACKEND_DL=OFF
"$CMAKE_BIN/cmake" --build "$WORK/build-android" --target qwen-tts -j 8

cd "$WORK/build-android"
sha256sum qwen-tts libggml-base.so libggml-cpu.so libggml.so
echo "Copiar al teléfono: adb push qwen-tts libggml*.so <pesos .gguf> /data/local/tmp/qwen/"
