#!/usr/bin/env bash
# 페이스노트 Android .aab 빌드 스크립트 (GitHub Actions: .github/workflows/build-aab.yml 에서 호출)
#
# 저장소 루트에서 실행합니다:  bash scripts/ci-build.sh
# 필요한 환경: Node 24, JDK 21, Android SDK (platform-tools / platforms;android-37 / build-tools;37.0.0)
# 선택 환경변수 (없으면 서명 없는 .aab 를 만듭니다):
#   KEYSTORE_BASE64, KEYSTORE_PASSWORD, KEY_ALIAS, KEY_PASSWORD
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
echo "[ci-build] 작업 폴더: $ROOT"

# ---------- 1. Android SDK 패키지 ----------
echo "[ci-build] 1/6 Android SDK 패키지 확인"
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-/usr/local/lib/android/sdk}}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/platform-tools:$PATH"
if ! command -v sdkmanager >/dev/null 2>&1; then
  CMDLINE_BIN="$(find "$ANDROID_HOME/cmdline-tools" -maxdepth 3 -name sdkmanager -type f 2>/dev/null | head -1 || true)"
  if [ -z "$CMDLINE_BIN" ]; then
    echo "[ci-build] sdkmanager 를 찾지 못했습니다 (ANDROID_HOME=$ANDROID_HOME)" >&2
    exit 1
  fi
  export PATH="$(dirname "$CMDLINE_BIN"):$PATH"
fi
echo "[ci-build] sdkmanager: $(command -v sdkmanager)"
yes | sdkmanager --licenses >/dev/null 2>&1 || true

echo "[ci-build] 현재 설치된 platform:"
ls "$ANDROID_HOME/platforms" 2>/dev/null || echo "  (없음)"

install_pkg() { sdkmanager --install "$1" >/dev/null 2>&1; }

# 'tools' 패키지는 최신 SDK 저장소에서 사라져 넣지 않습니다.
install_pkg "platform-tools" || echo "[ci-build] platform-tools 설치 실패(계속)"
install_pkg "build-tools;37.0.0" || echo "[ci-build] build-tools;37.0.0 설치 실패(계속)"

# compileSdk 37 플랫폼. 최신 SDK 저장소는 android-37.0 / 37.1 / 37.2 처럼
# 마이너 버전 이름으로 배포하므로, 이미 깔려 있으면 건너뛰고 없을 때만 시도합니다.
if ! ls "$ANDROID_HOME/platforms" 2>/dev/null | grep -q '^android-37'; then
  for p in "platforms;android-37" "platforms;android-37.0" "platforms;android-37.1" "platforms;android-37.2"; do
    if install_pkg "$p"; then
      echo "[ci-build] 설치됨: $p"
      break
    fi
  done
fi

echo "[ci-build] 빌드에 쓸 platform 목록:"
ls "$ANDROID_HOME/platforms" 2>/dev/null || true

# ---------- 2. npm 의존성 ----------
echo "[ci-build] 2/6 npm install"
npm install --no-audit --no-fund

# ---------- 3. 웹 자산 ----------
echo "[ci-build] 3/6 web 자산 → www/"
npm run copy:web

# ---------- 4. Capacitor ----------
echo "[ci-build] 4/6 cap add/sync android"
if [ ! -d android ]; then
  npx cap add android
fi
npx cap sync android

# ---------- 5. versionCode / versionName ----------
echo "[ci-build] 5/6 versionCode / versionName ← package.json"
python3 - <<'PY'
import json, pathlib, re

version = json.loads(pathlib.Path('package.json').read_text(encoding='utf-8'))['version']
parts = [int(p) for p in re.findall(r'\d+', version)[:3]] + [0, 0, 0]
major, minor, patch = parts[0], parts[1], parts[2]
version_code = major * 10000 + minor * 100 + patch

path = pathlib.Path('android/app/build.gradle')
src = path.read_text(encoding='utf-8')
src = re.sub(r'versionCode\s+\d+', f'versionCode {version_code}', src, count=1)
src = re.sub(r'versionName\s+"[^"]*"', f'versionName "{version}"', src, count=1)
path.write_text(src, encoding='utf-8')
print(f'[ci-build] versionName {version} / versionCode {version_code}')
PY

# ---------- 6. 릴리스 서명 (시크릿이 있을 때만) ----------
echo "[ci-build] 6/6 릴리스 서명 설정"
if [ -n "${KEYSTORE_BASE64:-}" ]; then
  KEYSTORE_PASSWORD="${KEYSTORE_PASSWORD:?KEYSTORE_PASSWORD 시크릿이 비어 있습니다}"
  KEY_ALIAS="${KEY_ALIAS:?KEY_ALIAS 시크릿이 비어 있습니다}"
  KEY_PASSWORD="${KEY_PASSWORD:-$KEYSTORE_PASSWORD}"

  echo "$KEYSTORE_BASE64" | base64 -d > android/release.keystore
  printf 'storeFile=../release.keystore\nstorePassword=%s\nkeyAlias=%s\nkeyPassword=%s\n' \
    "$KEYSTORE_PASSWORD" "$KEY_ALIAS" "$KEY_PASSWORD" > android/keystore.properties

  python3 - <<'PY'
import pathlib, re, sys

path = pathlib.Path('android/app/build.gradle')
src = path.read_text(encoding='utf-8')
if 'PACENOTE_SIGNING' in src:
    print('[ci-build] build.gradle 서명 설정은 이미 적용되어 있습니다')
    sys.exit(0)

header = '\n'.join([
    '// PACENOTE_SIGNING: keystore.properties 가 있을 때만 릴리스 서명을 사용한다',
    'def keystoreProperties = new Properties()',
    'def keystorePropertiesFile = rootProject.file("keystore.properties")',
    'if (keystorePropertiesFile.exists()) {',
    '    keystoreProperties.load(new FileInputStream(keystorePropertiesFile))',
    '}',
    '',
    '',
])

signing = '\n'.join([
    '    signingConfigs {',
    '        release {',
    '            if (keystorePropertiesFile.exists()) {',
    "                storeFile file(keystoreProperties['storeFile'])",
    "                storePassword keystoreProperties['storePassword']",
    "                keyAlias keystoreProperties['keyAlias']",
    "                keyPassword keystoreProperties['keyPassword']",
    '            }',
    '        }',
    '    }',
    '',
    '',
])

src, n = re.subn(r"(buildTypes\s*\{[\s\S]*?release\s*\{)",
                 r"\1\n            signingConfig signingConfigs.release // PACENOTE_SIGNING",
                 src, count=1)
if n != 1:
    raise SystemExit('release buildType not found in android/app/build.gradle')

marker = 'android {'
i = src.find(marker)
if i < 0:
    raise SystemExit('android block not found')
src = src[:i] + header + src[i:]
j = src.find(marker) + len(marker)
src = src[:j] + '\n' + signing + src[j:]

path.write_text(src, encoding='utf-8')
print('[ci-build] build.gradle 에 릴리스 서명 설정을 넣었습니다')
PY
else
  echo "[ci-build] 서명 시크릿이 없어 서명 없는 .aab 로 빌드합니다 (플레이 업로드 전 시크릿 4개를 넣으세요)"
fi

# ---------- 빌드 ----------
echo "[ci-build] ./gradlew bundleRelease"
cd android
chmod +x gradlew
# Maven Central 이 간헐적으로 429(Too Many Requests)를 돌려주는 경우가 있어
# Gradle 내부 재시도 설정 + 바깥 재시도 3회를 둡니다.
export GRADLE_OPTS="${GRADLE_OPTS:-} -Dorg.gradle.internal.repository.max.retries=5 -Dorg.gradle.internal.repository.initial.backoff=2000"
attempt=1
while :; do
  if ./gradlew bundleRelease --no-daemon --stacktrace; then
    break
  fi
  code=$?
  if [ "$attempt" -ge 3 ]; then
    echo "[ci-build] bundleRelease 가 3회 모두 실패했습니다 (마지막 종료 코드 $code)" >&2
    exit "$code"
  fi
  attempt=$((attempt + 1))
  echo "[ci-build] bundleRelease 실패 → 30초 뒤 재시도 ($attempt/3)"
  sleep 30
done

echo "[ci-build] 생성된 .aab"
cd "$ROOT"
find android/app/build/outputs/bundle -name '*.aab' -exec ls -lh {} \;
