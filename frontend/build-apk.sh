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
    'platforms;android-34' \
    'build-tools;34.0.0' \
    'ndk;26.1.10909125'

flet build apk --verbose
