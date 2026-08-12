#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

if [[ -f android/gradlew && -f android/gradle/wrapper/gradle-wrapper.jar ]]; then
  exit 0
fi

scaffold_root="$(mktemp -d)"
trap 'rm -rf "$scaffold_root"' EXIT

flutter create \
  --platforms=android \
  --project-name=servigo_mobile \
  --org=mn.servigo \
  "$scaffold_root/scaffold"

cp "$scaffold_root/scaffold/android/gradlew" android/gradlew
cp "$scaffold_root/scaffold/android/gradlew.bat" android/gradlew.bat
mkdir -p android/gradle/wrapper
cp "$scaffold_root/scaffold/android/gradle/wrapper/gradle-wrapper.jar" android/gradle/wrapper/gradle-wrapper.jar
cp "$scaffold_root/scaffold/android/gradle/wrapper/gradle-wrapper.properties" android/gradle/wrapper/gradle-wrapper.properties
chmod +x android/gradlew
