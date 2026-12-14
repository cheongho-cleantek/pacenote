# 페이스노트 — Google Play 출시 가이드

마라톤·운동 대시보드 앱 **페이스노트(PaceNote)** 를 구글 플레이스토어에 올리기까지의 순서를 정리했습니다.
코드는 모두 이 폴더(`apps/marathon-dashboard`) 기준입니다.

- 패키지 ID: `com.cheongho.pacenote`
- 앱 이름: `페이스노트` (스토어 노출명 예: `페이스노트 — 마라톤 훈련 대시보드`)
- 버전: `1.0.0` (versionCode `10000`)
- 웹 자산: `index.html` · `manifest.json` · `sw.js` · `privacy.html` · `icons/`
- 안드로이드: Capacitor 9 (`webDir: www`) → `bundleRelease` 로 `.aab` 생성
- 빌드 환경: **Node 24 · JDK 21 · Android SDK Platform 37 (Android 17) · Gradle 9.8.2 / AGP 9.4.1**

> **왜 Node 24 / JDK 21인가** — 2026년 8월 31일부터 구글 플레이는 새 앱과 업데이트에 **Android 16(API 36) 이상 타깃**을 요구합니다. API 34를 타깃하던 예전 방식(Capacitor 6 · Node 20 · JDK 17)으로 만든 번들은 지금 업로드가 거부됩니다. API 36 이상을 타깃하는 현재 Capacitor 안드로이드 템플릿(9.x)이 API 37을 기본으로 쓰고, 그 세대가 Node 24와 JDK 21을 요구합니다. 그래서 이 패키지는 Capacitor 9 기준입니다.

---

## 0. 폴더 구성

| 파일 | 역할 |
|---|---|
| `index.html` | 앱 본체 (단일 파일, 외부 CDN 없음). PWA meta + manifest 연결 + Service Worker 등록 |
| `manifest.json` | PWA 매니페스트 (standalone, 테마/배경색, 192·512 아이콘) |
| `sw.js` | 오프라인 정적 캐시 Service Worker |
| `privacy.html` | 플레이스토어 제출용 개인정보처리방침 (한국어 + 영문 요약) |
| `icons/icon-192.png` · `icons/icon-512.png` | 앱 아이콘 (512는 스토어 등록 아이콘으로도 사용) |
| `tools/make_icons.py` | 아이콘 재생성 스크립트 (`python3 tools/make_icons.py`) |
| `package.json` · `capacitor.config.json` | Capacitor 설정 (appId/appName/webDir) |
| `scripts/copy-web.mjs` | 웹 자산 → `www/` 복사 (cap sync 전에 실행) |
| `.github/workflows/build-aab.yml` | GitHub Actions: Node 24 + JDK 21 + Android SDK 37 → `.aab` 아티팩트 |

---

## 1. 문의 이메일 (반영 완료)

`privacy.html` 의 문의처 이메일은 **`pharaoh1@hanmail.net`** 으로 반영되어 있습니다.
(한국어 본문 1곳 + 영문 요약 1곳, 같은 주소)

> 플레이 콘솔에 등록하는 **개발자 연락처 이메일**도 같은 주소(`pharaoh1@hanmail.net`)로 넣어야 심사에서 문제가 없습니다.

그 밖에 선택 사항:

- `STORE_GUIDE.md` 의 스토어 문구에서 앱 소개 톤·문장 다듬기
- 스토어용 **피처 그래픽 1024×500** 이미지는 따로 만들어야 합니다 (스크린샷도 최소 2장)

---

## 2. GitHub 저장소 (배포 완료)

- 저장소: **https://github.com/cheongho-cleantek/pacenote** (public, 기본 브랜치 `main`)
- 저장소 루트에 `index.html`, `.github/`, `package.json` 이 바로 보이도록 올렸습니다.
- 저장소를 새로 만들거나 이 폴더를 다시 올릴 때:

```bash
cd apps/marathon-dashboard
git init
git add .
git commit -m "feat: 페이스노트 1.0.0 — 마라톤 훈련 대시보드 PWA + Capacitor"
git branch -M main
git remote add origin https://github.com/cheongho-cleantek/pacenote.git
git push -u origin main
```

`.gitignore` 에 `android/`, `www/`, `*.keystore`, `keystore.properties` 가 들어 있어 서명 키가 저장소에 올라가지 않습니다.

> 앱 소스(`index.html` 등)는 Pickle 이 git 으로 올릴 수 있지만, `.github/workflows/*` 파일은 GitHub 연결 권한상 git push 가 거부됩니다. 워크플로우를 고칠 때는 GitHub 웹 화면에서 편집하거나, 아래처럼 빌드 로직을 `scripts/ci-build.sh` 에 두고 그 파일만 push 하는 편이 빠릅니다.

---

## 3. 개인정보처리방침 URL (배포 완료 — 플레이 콘솔에 이 주소를 넣으세요)

GitHub Pages 설정: **Settings → Pages → Deploy from a branch / `main` / `/ (root)`**

```
https://cheongho-cleantek.github.io/pacenote/privacy.html     ← 플레이 콘솔 '개인정보처리방침'에 입력
https://cheongho-cleantek.github.io/pacenote/                 ← 앱 웹 버전(PWA)
https://cheongho-cleantek.github.io/pacenote/index.html
```

세 주소 모두 HTTP 200 응답을 확인했습니다. 방침 본문의 문의 이메일은 `pharaoh1@hanmail.net` 입니다.

---

## 4. 업로드용 서명 키 만들기 (최초 1회)

```bash
keytool -genkeypair -v \
  -keystore release.keystore \
  -alias pacenote \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -storetype JKS
```

- 비밀번호와 alias(`pacenote`)를 기록해 두세요. **이 키를 잃으면 같은 앱으로 업데이트를 올릴 수 없습니다.** 안전한 곳에 백업하세요.
- `release.keystore` 는 절대 저장소에 커밋하지 마세요.

base64로 변환해 GitHub Secret에 넣습니다:

```bash
# macOS / Linux
base64 -i release.keystore | tr -d '\n' > keystore.b64
# Windows(PowerShell)
[Convert]::ToBase64String([IO.File]::ReadAllBytes("release.keystore")) > keystore.b64
```

---

## 5. GitHub Secrets 등록

저장소 → **Settings → Secrets and variables → Actions → New repository secret**

| Secret 이름 | 값 |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | `keystore.b64` 파일 내용 전체 (한 줄) |
| `ANDROID_KEYSTORE_PASSWORD` | 키스토어 비밀번호 |
| `ANDROID_KEY_ALIAS` | `pacenote` |
| `ANDROID_KEY_PASSWORD` | 키 비밀번호 (보통 키스토어와 동일) |

- **네 개를 모두 넣으면 서명된 `.aab`** 가 만들어져 그대로 플레이에 올릴 수 있습니다.
- 넣지 않으면 **서명 없는 `.aab`** 가 만들어집니다. 플레이 콘솔은 첫 업로드에 서명된 번들을 요구하므로, 실제 출시에는 시크릿을 넣으세요.
  (서명 없이 빌드하면 `app-release.aab` 가 생성되며, `jarsigner` 로 직접 서명할 수도 있습니다.)

---

## 6. `.aab` 빌드해서 내려받기

1. 저장소 → **Actions** 탭 → 왼쪽에서 **Build Android AAB** 선택
2. **Run workflow** → Branch `main` → Run
3. **2~4분** 뒤 초록 체크가 뜨면(실측 1분 44초), 실행 결과 페이지 맨 아래 **Artifacts** 의 `pacenote-aab` 를 클릭해 zip을 내려받습니다.
4. 압축을 풀면 `app-release.aab` (현재 약 1.6MB).

> **현재 상태**: 서명 시크릿이 없어 **서명 없는 `.aab`** 가 만들어집니다. 플레이 콘솔 첫 업로드는 서명이 필요하므로 4~5번(키 생성 → Secrets 4개 등록)을 먼저 하세요. 시크릿 4개가 들어가면 같은 워크플로우가 자동으로 서명해 줍니다.

빌드 흐름: `.github/workflows/build-aab.yml` → `scripts/ci-build.sh`

```
scripts/ci-build.sh
├─ sdkmanager: platform-tools, build-tools;37.0.0, (없을 때만) platforms;android-37.x
├─ npm install
├─ npm run copy:web            (index/privacy/manifest/sw/icons → www/)
├─ npx cap add android         (android/ 없을 때만 — CLI에 들어 있는 최신 템플릿 사용)
├─ npx cap sync android
├─ versionCode/versionName ← package.json version
├─ (시크릿 있으면) 키스토어 복원 + build.gradle 서명 설정 주입
└─ ./gradlew bundleRelease
   → android/app/build/outputs/bundle/release/app-release.aab
```

> 워크플로우는 `android-actions/setup-android` 액션을 쓰지 않습니다. 그 액션이 요청하는 `tools` 패키지가 최신 SDK 저장소에서 빠져 실패하기 때문입니다. 러너에 미리 깔린 Android SDK 를 그대로 쓰고 필요한 패키지만 `sdkmanager` 로 받습니다. 빌드 로직은 `scripts/ci-build.sh` 에 있어, 워크플로우 파일을 건드리지 않고 이 파일만 고쳐 푸시하면 됩니다(푸시하면 자동 재빌드).

로컬에서 직접 빌드하려면 (Node 24 · JDK 21 · Android SDK Platform 37 필요):

```bash
npm install
npm run add:android   # 최초 1회
npm run build:aab     # www 복사 → cap sync → bundleRelease
```

---

## 7. 플레이 콘솔 등록 순서

1. **Play Console → 앱 만들기**
   - 앱 이름: `페이스노트`
   - 기본 언어: 한국어
   - 앱 또는 게임: 앱 / 무료
2. **테스트 → 내부 테스트 → 새 버전 만들기** → `app-release.aab` 업로드
   (첫 업로드는 내부 테스트 트랙을 권장. 서명 키를 넣었다면 업로드 즉시 서명 검증을 통과합니다.)
3. **앱 콘텐츠** 항목을 모두 채웁니다.
   - 개인정보처리방침: 3번에서 만든 URL
   - 광고: **광고 없음**
   - 앱 액세스: **모든 기능이 제한 없이 제공됩니다** (로그인 없음)
   - 콘텐츠 등급 설문: 폭력·성·약물·도박 등 모두 '아니오'
   - 타깃층: 만 13세 이상 권장, 아동 대상 아님
   - 데이터 보안: **수집하거나 공유하는 데이터 없음** (아래 표 참고)
   - 뉴스 앱 아님 / 정부 앱 아님
4. **스토어 등록정보**
   - 앱 이름(30자 이내): `페이스노트 — 마라톤 훈련 대시보드`
   - 짧은 설명 / 자세한 설명: 아래 8번 문구 사용
   - 앱 아이콘: `icons/icon-512.png`
   - 피처 그래픽: 1024×500 PNG (직접 제작)
   - 휴대폰 스크린샷 2장 이상 (앱을 폰 브라우저나 빌드한 앱에서 열어 캡처)
5. **검토 제출** → 보통 1~3일 내 심사 결과.

### 데이터 보안 설문 답변

| 질문 | 답 |
|---|---|
| 앱이 필수 사용자 데이터 유형을 수집하거나 공유하나요? | **아니요** |
| 데이터가 전송 중 암호화되나요? | (수집하지 않으므로 해당 없음 / 질문이 뜨면 '예') |
| 사용자가 데이터 삭제를 요청할 수 있나요? | (해당 없음 — 앱 안에서 직접 삭제) |
| 데이터 처리에 제3자가 있나요? | 없음 |

방침 본문과 동일하게 "모든 기록은 기기 내부(localStorage)에만 저장, 외부 전송 없음" 으로 일관되게 답하면 됩니다.

---

## 8. 스토어 문구

**짧은 설명 (80자 이내)**

```
마라톤 목표 기록·D-day·페이스 밴드·심박 존·월별 마일리지를 한 화면에서 기록하세요.
```

**자세한 설명**

```
페이스노트는 마라톤과 러닝 훈련을 한 화면에서 관리하는 대시보드입니다.
목표 대회와 완주 기록만 입력하면, 그 목표에 맞춘 페이스와 심박 구간이 자동으로 계산됩니다.

■ 목표 대회 D-day
대회 날짜를 넣으면 D-day와 남은 훈련 주수가 자동으로 바뀝니다. 대회가 끝나면 다음 대회로 목표를 바꿔 이어서 쓸 수 있습니다.

■ 페이스 밴드
목표 완주 기록에서 5K·10K·하프·30K·35K 등 구간별 통과 시간을 자동 계산합니다. 레이스 당일 손목에 적어 두기 좋은 숫자 그대로입니다.

■ 심박 존 (%HRR)
최대심박수와 안정 시 심박수만 넣으면 카르보넨(여유심박) 방식으로 Z1~Z5 구간이 계산되고, 각 존에 해당하는 훈련 페이스와 용도가 함께 나옵니다.

■ 월별 마일리지와 추세
이번 달 누적 주행거리, 일평균, 월말 예상치, 최근 3개월 목표 달성률을 보여 줍니다. 일별 러닝 거리는 막대 그래프로 한눈에 들어옵니다.

■ 하루 기록
러닝(km) · 웨이트(세트) · 크로스 트레이닝(분)과 식단 메모, 섭취/운동 소모 칼로리를 날짜별로 남깁니다. 기초대사량을 포함한 일일 칼로리 수지도 계산됩니다. 날짜를 골라 언제든 수정하거나 삭제할 수 있습니다.

■ 내 기록은 내 기기에만
회원가입도, 로그인도, 서버도 없습니다. 모든 기록은 사용자 기기 안에만 저장되고 외부로 전송되지 않습니다. 광고·분석·추적 도구도 넣지 않았습니다. 기기를 바꿀 때는 설정 화면의 JSON 내보내기로 백업하고 새 기기에서 불러오면 됩니다.

■ 이런 분께
- 첫 풀코스 완주를 준비하는 러너
- 서브4·서브3:30 같은 목표 기록을 세워 둔 러너
- 종이 수첩 대신 폰으로 훈련 일지를 남기고 싶은 분

페이스노트는 특정 훈련 프로그램을 강요하지 않습니다. 기록과 계산을 도구로 제공하고, 훈련 판단은 러너에게 남겨 둡니다.
```

**카테고리**: 건강 및 피트니스 / **태그**: 러닝, 마라톤, 훈련일지, 페이스 계산

---

## 9. 업데이트할 때

1. `package.json` 의 `version` 을 올립니다 (예: `1.0.0` → `1.0.1`).
   - Actions가 이 값을 읽어 `versionName 1.0.1` / `versionCode 10001` 로 넣습니다.
2. `sw.js` 의 `CACHE_VERSION` 도 같은 버전으로 올립니다 (`pacenote-v1.0.1`).
   - 기기에 남은 예전 `index.html` 캐시를 지우는 역할입니다. 안 올리면 업데이트 후에도 예전 화면이 보일 수 있습니다.
   - `versionCode` 는 **반드시 이전보다 커야** 플레이가 업로드를 받습니다. `주.부.수` 를 올리면 자동으로 증가합니다.
2. `main` 에 push 하거나 Actions에서 수동 실행 → 새 `.aab` 다운로드 → 내부 테스트 → 프로덕션 승격.

---

## 10. 문제 해결

| 증상 | 원인 / 해결 |
|---|---|
| `Failed to find package 'tools'` (Set up Android SDK 단계) | `android-actions/setup-android` 액션이 요청하는 `tools` 패키지가 최신 SDK 저장소에서 빠졌습니다. 이 저장소는 그 액션을 쓰지 않고 `scripts/ci-build.sh` 에서 필요한 패키지만 받습니다 |
| `Failed to find package 'platforms;android-37'` | 최신 SDK 저장소는 플랫폼을 `android-37.0` / `37.1` / `37.2` 로 배포합니다. 스크립트가 이미 깔린 플랫폼을 먼저 보고 없을 때만 후보 이름을 차례로 시도합니다 |
| `refusing to allow a GitHub App to create or update workflow ... without workflows permission` | 저장소에 연결된 GitHub 앱에 workflow 쓰기 권한이 없을 때 나는 오류입니다. `.github/workflows/*` 는 GitHub 웹 화면에서 편집하거나, 빌드 로직을 `scripts/ci-build.sh` 로 옮겨 그 파일만 push 하세요 |
| `SDK location not found` | 러너의 `ANDROID_HOME` 이 비어 있거나 `sdkmanager` 설치 실패. `scripts/ci-build.sh` 1단계 로그에서 sdkmanager 경로와 설치된 platform 목록을 확인 |
| `Unsupported class file major version` | JDK 버전 불일치. Capacitor 9 / AGP 9은 **JDK 21** 로 빌드하세요 |
| `targetSdkVersion` 심사 거부 | 플레이는 새 앱·업데이트에 API 36 이상 타깃을 요구합니다. 이 템플릿은 API 37(compileSdk/targetSdk 37, minSdk 26)이라 해당 없음. 직접 낮췄다면 `android/variables.gradle` 의 `targetSdkVersion` 을 37로 되돌리세요 |
| `versionCode already used` | `package.json` version을 올리지 않음 (1.0.0 → 10000) |
| 서명 오류로 업로드 거부 | Secrets 4개 확인. 키스토어 비밀번호/alias 오타가 흔함 |
| `npm ci` 실패 | 이 저장소에는 lock 파일이 없어 워크플로우는 `npm install` 을 씁니다. 로컬에서 `npm install` 후 lock 파일을 커밋하면 `npm ci` 로 바꿔도 됩니다 |
| 앱에서 아이콘이 기본 안드로이드 아이콘 | `cap sync` 전에 `www/icons/` 가 비어 있음 → `npm run copy:web` 먼저 실행 |
| 백업 파일이 안 내려받아짐 | 안드로이드 WebView는 blob 다운로드를 막는 경우가 있습니다. 앱 설정의 **“백업 데이터를 텍스트로 보기”** 로 복사해 보관하세요 (웹 버전에서는 파일로 바로 내려받힘) |

---

## 11. 앱이 저장하는 것 / 저장하지 않는 것

- 저장: 목표(대회명·날짜·기록·심박·기초대사량·월 목표), 날짜별 러닝/웨이트/크로스, 식단 메모, 섭취·소모 칼로리, 마지막 탭 — 모두 `localStorage` 키 `pacenote:data:v1` 하나에 JSON으로 저장.
- 저장하지 않음: 계정, 위치, 연락처, 사진, 광고 ID, 분석 이벤트. 네트워크 요청은 Service Worker의 정적 파일 캐시뿐입니다.
