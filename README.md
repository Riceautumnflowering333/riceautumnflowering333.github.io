# 임상운동역학연구실 홈페이지

GitHub Pages(홈페이지) + Supabase(로그인·데이터)로 운영합니다.

- **구성원 가입 → 관리자 승인** 후, 각자 홈페이지에서 로그인해 사진·소개·연락처를 직접 수정 (GitHub 계정 불필요)
- **바로 반영**: 저장하면 홈페이지에 즉시 보입니다
- **논문**: ORCID·Semantic Scholar로 매주 자동 수집 + 구성원이 DOI만 넣어 직접 등록
- **소식·장비**: 논문 게재·수상·학회 소식과 공지(연구생 모집)를 올리고, 장비 상태를 변경
- **관리자 페이지**: 가입 승인, 모든 구성원 정보 수정, 아이디 확인, 비밀번호 즉시 초기화, 관리자 지정
- **매일 백업**: 공개 데이터를 저장소에 백업 (Supabase 장애 시 자동으로 백업본 표시)

운영 방법은 [ADMIN_GUIDE.md](ADMIN_GUIDE.md), 보안 설계는 [SECURITY.md](SECURITY.md)를 보세요.

---

## 처음 설치 (관리자 1회, 약 30분)

### 1. GitHub
1. 본인 GitHub 계정으로 로그인 → `+` → **New organization** → **Free** (예: `khu-cbm`)
2. Organization 안에서 **New repository** → 이름 **`khu-cbm.github.io`** → **Public** → 빈 저장소로 생성
3. 공동 관리자(교수님 등)도 Organization **Owner**로 초대해 두면 안전합니다.

### 2. Supabase 프로젝트 만들기
1. [supabase.com](https://supabase.com) 가입 (GitHub 계정으로 로그인 가능) → **New project**
2. Region: **Northeast Asia (Seoul)**, 데이터베이스 비밀번호는 길게 만들어 안전한 곳에 보관

### 3. 데이터베이스 설정
1. Supabase → **SQL Editor** → New query
2. `supabase/setup.sql` 내용을 전부 붙여넣고, 맨 위 `YOUR_EMAIL@example.com` 을 **관리자 본인 이메일**로 바꾼 뒤 **Run**
3. "Success" 가 나오면 완료입니다. (여러 번 실행해도 안전합니다)

### 4. 로그인 설정
Supabase → **Authentication**
1. **URL Configuration**
   - Site URL: `https://khu-cbm.github.io`
   - Redirect URLs: `https://khu-cbm.github.io/**` 추가
2. **Sign In / Providers → Email**
   - **Confirm email: 켜기** (꼭 켜 두세요 — 보안에 필요)
   - Minimum password length: **8** 이상

### 5. 홈페이지에 Supabase 연결
Supabase → **Project Settings → API Keys** 에서 복사해 `_config.yml` 에 넣습니다.
```yaml
supabase:
  url: "https://xxxxxxxx.supabase.co"      # Project URL
  anon_key: "sb_publishable_..."            # Publishable 키 (또는 legacy anon 키)
```
이 두 값은 공개되어도 안전합니다. **Secret 키(service_role)는 절대 여기에 넣지 마세요.**

### 6. GitHub 저장소 설정
저장소 → **Settings**
1. **Secrets and variables → Actions → New repository secret**
   - Name: `SUPABASE_SERVICE_KEY` / Secret: Supabase의 **Secret 키** (`sb_secret_...`) — 자동 논문 수집·백업용
   - (Project URL 은 공개 정보라 `.github/workflows/*.yml` 에 직접 적혀 있습니다. 다른 프로젝트로 옮기면 그 주소도 바꾸세요)
2. **Pages → Build and deployment → Source: GitHub Actions**
3. **Actions → General → Workflow permissions: Read and write permissions** → Save

### 7. 코드 올리기
이 폴더 전체를 저장소에 올립니다 (`.github` 숨김 폴더 포함). 몇 분 뒤 `https://khu-cbm.github.io` 가 열립니다.

### 8. 관리자 계정 만들기
1. 홈페이지 → **로그인 → 회원가입**에서 3번에 적은 관리자 이메일로 가입
2. 받은 메일의 인증 링크 클릭 → 로그인하면 바로 **관리자**입니다 (상단에 "관리자" 메뉴)
3. 구성원들에게 홈페이지 주소를 알려 주고 회원가입하게 한 뒤, 관리자 페이지에서 승인합니다.

### 9. 마무리
- **Actions → 매일 백업 → Run workflow** 를 한 번 실행해 백업이 되는지 확인
- 학교 로고: 경희대 공식 UI의 대학휘장 A타입(`assets/img/khu-seal.webp`)을 사용합니다. 바꾸려면 파일을 교체하고 `_config.yml` 의 `logo` 를 고칩니다.

---

## 폴더 구조
```
_config.yml              연구실 이름·소개·연락처·Supabase 연결
supabase/setup.sql       데이터베이스·권한 설정 (Supabase SQL Editor에서 실행)
assets/js/lab.js         홈페이지 기능 (로그인, 편집, 관리자)
assets/css/style.css     디자인 (맨 위 --accent 로 포인트 색 변경)
assets/data/snapshot.json  매일 백업 (자동 생성)
scripts/                 논문 자동 수집·백업 스크립트
.github/workflows/       배포·논문 수집(매주)·백업(매일)
```
