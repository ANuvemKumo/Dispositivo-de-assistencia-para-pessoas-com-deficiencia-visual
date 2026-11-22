#!/bin/sh
set -eu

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
flet build apk --python-version 3.12 --arch arm64-v8a --verbose
