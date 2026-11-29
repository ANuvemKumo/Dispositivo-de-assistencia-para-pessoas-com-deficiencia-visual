#!/bin/sh
set -eu

# Keep the packaged Python app and the native Android runtime on the same
# CPython line. The manual Flutter build below does not inherit Flet's CLI flag.
export SERIOUS_PYTHON_VERSION=3.12

SDKMANAGER="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
if [ ! -x "$SDKMANAGER" ]; then
    mkdir -p "$ANDROID_HOME/cmdline-tools" /tmp/android-cmdline-tools
    curl -fL \
        https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip \
        -o /tmp/android-cmdline-tools.zip
    unzip -q /tmp/android-cmdline-tools.zip -d /tmp/android-cmdline-tools
    mv /tmp/android-cmdline-tools/cmdline-tools "$ANDROID_HOME/cmdline-tools/latest"
    rm -rf /tmp/android-cmdline-tools /tmp/android-cmdline-tools.zip
fi

yes | "$SDKMANAGER" --sdk_root="$ANDROID_HOME" --licenses >/dev/null
"$SDKMANAGER" --sdk_root="$ANDROID_HOME" \
    platform-tools \
    'platforms;android-36' \
    'build-tools;36.0.0'

# Flet 0.25 left Groovy Gradle files in the cached project. When both file
# formats exist, Gradle selects those older files (AGP 8.3.1) over Flet 0.86's
# Kotlin DSL template (AGP 8.11.1). Remove only the stale generated configs;
# keep the APK, SDK and all downloaded build caches.
ANDROID_PROJECT="$PWD/build/flutter/android"
if [ -d "$ANDROID_PROJECT" ]; then
    rm -f \
        "$ANDROID_PROJECT/settings.gradle" \
        "$ANDROID_PROJECT/build.gradle" \
        "$ANDROID_PROJECT/app/build.gradle"
fi

python -m fleat setup-android

# The Flutter project in build/ is persisted between Docker runs, but its
# .dart_tool/package_config.json points into /root/.pub-cache. Since the
# container is started with --rm, restore those packages before `flet build`
# invokes the serious_python Dart entrypoint.
FLUTTER_PROJECT="$PWD/build/flutter"
if [ -f "$FLUTTER_PROJECT/pubspec.yaml" ]; then
    (cd "$FLUTTER_PROJECT" && flutter pub get)
fi

flet build apk --python-version 3.12 --arch arm64-v8a --verbose

# Flet 0.86.5 does not apply tool.flet.android.queries from pyproject.toml.
# Android 11+ needs this visibility entry to find the installed TTS engine.
ANDROID_MANIFEST="$FLUTTER_PROJECT/android/app/src/main/AndroidManifest.xml"
python ./patch_android_tts_query.py "$ANDROID_MANIFEST"

# Rebuild the release APK after patching the generated manifest. Flet already
# generated the Dart/Python assets and Gradle project in the previous command.
export SERIOUS_PYTHON_SITE_PACKAGES="$PWD/build/site-packages"
(cd "$FLUTTER_PROJECT/android" && ./gradlew --stop)
(cd "$FLUTTER_PROJECT" && flutter build apk --release --target-platform android-arm64)
cp "$FLUTTER_PROJECT/build/app/outputs/flutter-apk/app-release.apk" \
  "$PWD/build/apk/visao-ativa-mobile.apk"
echo "APK final com a consulta TTS atualizado em build/apk/visao-ativa-mobile.apk."
