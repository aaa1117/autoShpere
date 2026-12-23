#!/usr/bin/env bash
# Creates a lightweight Android emulator (AVD) for AutoSphere development.
#
# Needs (about 1.1 GB to download, about 4 GB on disk after the first boot):
#   sdkmanager "emulator" "system-images;android-34;google_atd;x86_64"
#
# Why this image: "google_atd" (Automated Test Device) is Google's slimmed-down image. It
# includes Google Play Services, which the Kotlin module checks and which the trip-logger
# experiment needs for Fused Location. It is about 700 MB, compared with 1.6 GB for the full
# "google_apis" image. Android 14 (API 34) has the strict foreground-service rules we must
# respect. x86_64 runs at full speed with KVM.
#
# Light settings: 2 GB RAM, 4 CPU cores, a 720x1520 screen, no camera or microphone,
# no snapshots (they would use about 2 GB more disk; a cold boot takes about 40 s).
set -euo pipefail

SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
NAME="${1:-autosphere_api34}"
IMG="system-images/android-34/google_atd/x86_64"
AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"

[ -x "$SDK/emulator/emulator" ] || { echo "Missing $SDK/emulator. Install the 'emulator' package."; exit 1; }
[ -f "$SDK/$IMG/system.img" ]   || { echo "Missing $SDK/$IMG. Install the system image."; exit 1; }
[ -r /dev/kvm ] && [ -w /dev/kvm ] || { echo "No KVM access: add yourself to the 'kvm' group."; exit 1; }

if [ -e "$AVD_HOME/$NAME.avd" ]; then
  echo "AVD '$NAME' already exists in $AVD_HOME. Not touching it."; exit 0
fi
mkdir -p "$AVD_HOME/$NAME.avd"

cat > "$AVD_HOME/$NAME.ini" <<EOF
avd.ini.encoding=UTF-8
path=$AVD_HOME/$NAME.avd
path.rel=avd/$NAME.avd
target=android-34
EOF

cat > "$AVD_HOME/$NAME.avd/config.ini" <<EOF
AvdId=$NAME
avd.ini.displayname=AutoSphere API 34 (light)
abi.type=x86_64
hw.cpu.arch=x86_64
hw.cpu.ncore=4
hw.ramSize=2048
vm.heapSize=256
disk.dataPartition.size=4G
image.sysdir.1=$IMG/
tag.id=google_atd
tag.display=Google ATD
PlayStore.enabled=false
hw.lcd.width=720
hw.lcd.height=1520
hw.lcd.density=320
hw.keyboard=yes
hw.gpu.enabled=yes
hw.gpu.mode=auto
hw.gps=yes
hw.battery=yes
hw.accelerometer=yes
hw.sensors.orientation=yes
hw.audioInput=no
hw.camera.back=none
hw.camera.front=none
fastboot.forceColdBoot=yes
showDeviceFrame=no
EOF
echo "Created AVD '$NAME'. Start it with:"
echo "  $SDK/emulator/emulator -avd $NAME -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect"
# google_atd renders a blank screen (and blank screenshots), so -no-window is fine; the tests read
# the UI hierarchy instead. Keep the emulator as a foreground or managed process: started as a
# detached child of a short-lived shell, it was terminated twice during testing.
