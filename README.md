# 페이스노트 (PaceNote) — 마라톤 훈련 대시보드

목표 대회 D-day, 페이스 밴드, 여유심박(%HRR) 존, 월별 마일리지, 일별 운동·식단·칼로리 수지를 한 화면에서 보는 마라톤 훈련 대시보드입니다.
설치·계정·서버가 없고, 입력한 기록은 **기기 안(localStorage)에만** 저장됩니다.

- 웹/PWA: `index.html` (외부 CDN 없음, 단일 파일)
- 안드로이드: Capacitor 9 → GitHub Actions에서 `.aab` 자동 빌드 (Node 24 · JDK 21 · Android SDK 37)
- 출시 절차: **[STORE_GUIDE.md](STORE_GUIDE.md)** 참고 (서명 키, Secrets, 스토어 문구, 심사 항목)

## 배포 주소 (GitHub Pages)

- 앱: https://cheongho-cleantek.github.io/pacenote/
- 개인정보처리방침: https://cheongho-cleantek.github.io/pacenote/privacy.html (플레이 콘솔에 이 주소 사용)
- 저장소: https://github.com/cheongho-cleantek/pacenote

## 빠르게 열어 보기

```bash
# 파일을 그대로 브라우저로 열어도 동작합니다
open index.html            # macOS
xdg-open index.html        # Linux
# 또는 로컬 서버 (Service Worker/PWA 확인용)
python3 -m http.server 8080
```

## 안드로이드 번들 빌드

```bash
npm install
npm run add:android     # 최초 1회 (android/ 생성)
npm run build:aab       # www 복사 → cap sync → ./gradlew bundleRelease
```

JDK 21 + Android SDK(platform 37)가 필요합니다. CI에서는 `.github/workflows/build-aab.yml` 이 `scripts/ci-build.sh` 를 호출해 같은 일을 합니다. 빌드 로직은 그 스크립트에 있으니, 빌드 설정을 고칠 때는 스크립트만 수정해 push 하면 자동으로 다시 빌드됩니다.

## 자체 점검

```bash
python3 tools/verify_app.py          # JS 구문, id 연결, 55개 로직 테스트, manifest/아이콘/개인정보 점검
python3 tools/make_icons.py          # 아이콘 재생성 (192 / 512)
```

## 앱이 저장하는 것

| 키 | 내용 |
|---|---|
| `pacenote:data:v1` | `{ settings, entries }` — 목표 설정과 날짜별 기록 전체 (JSON) |
| `pacenote:tab` | 마지막으로 연 탭 번호 |

백업은 설정 화면의 **JSON 내보내기**, 복원은 **JSON 불러오기**(파일 또는 붙여넣기)로 합니다.
