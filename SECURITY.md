# 보안 설계

## 권한 구조
| 누구 | 할 수 있는 것 |
|---|---|
| 방문자 | 공개된 구성원·논문·갤러리·장비 보기 |
| 가입 대기 / 거절된 계정 | 아무것도 못 함 (본인 계정 상태만 확인) |
| 승인된 구성원 | **본인** 카드 수정, 갤러리 사진 올리기(본인 것만 삭제), 장비 등록·수정, 논문 등록(본인 것만 수정·삭제) |
| 관리자 | 위 전부 + 가입 승인/거절, 모든 구성원 정보 수정, 숨기기, 비밀번호 초기화, 관리자 지정, 장비·논문·사진 삭제 |

## 어떻게 막고 있나
- **DB 단에서 강제 (Row Level Security)**: 모든 권한 검사는 Supabase 데이터베이스 정책으로 합니다. 홈페이지 코드를 조작하거나 API를 직접 호출해도 권한 밖의 일은 할 수 없습니다.
- **보호 필드**: 일반 구성원은 계정 연결, 공개 여부, 정렬, 논문 숨김·출처 같은 값을 바꿀 수 없습니다 (DB 트리거가 되돌림). 본인 승인 상태나 관리자 권한도 스스로 바꿀 수 없습니다.
- **마지막 관리자 보호**: 관리자가 0명이 되는 변경은 거부됩니다.
- **비밀번호**: Supabase Auth가 bcrypt로 암호화해 저장합니다. 관리자도 볼 수 없습니다. 초기화 시 임시 비밀번호는 한 번만 보이고, 기존 로그인은 끊기며, 본인이 새 비밀번호를 정하게 됩니다.
- **메일 인증**: 가입 시 이메일 인증이 필요합니다 (Supabase 설정에서 Confirm email 켜기). 관리자 이메일을 남이 먼저 가입해도 메일 인증을 못 하면 로그인할 수 없습니다.
- **입력값 검사 (XSS 방지)**
  - 화면에 표시할 때 모든 값을 이스케이프합니다.
  - DB에서도 링크는 `http(s)://`, 사진은 `https://` 로 시작하는 값만 허용하고 글자 수를 제한합니다.
- **사진 업로드**: 승인된 사람만, 본인 폴더에만, JPG·PNG·WebP 사진과 mp4·webm·mov 영상만, 파일당 최대 50MB까지 올릴 수 있습니다. 사진은 브라우저에서 자동으로 줄여서 올립니다. YouTube는 링크만 허용 주소 형식으로 저장합니다.
- **콘텐츠 보안 정책 (CSP)**: 이 사이트 자신과 Supabase, Crossref 외의 스크립트 실행이나 통신은 차단됩니다.
- **키 관리**
  - `_config.yml` 의 Publishable(anon) 키는 공개용입니다. 권한은 위 DB 정책으로 막혀 있습니다.
  - **Secret(service_role) 키는 GitHub Secrets 에만** 저장하며, 자동 논문 수집·백업에만 씁니다. 절대 코드에 넣지 마세요.
- **로그인 관련 페이지**(`/login/`, `/my/`, `/admin/`)는 검색엔진에 노출되지 않게 설정했습니다.

## 관리자 점검 목록
- [ ] Supabase Authentication → Email → **Confirm email 켜짐**
- [ ] Supabase Authentication → URL Configuration → Redirect URLs 에 **우리 홈페이지 주소만** 등록
- [ ] GitHub 저장소에 Secret 키가 올라가지 않았는지 (`_config.yml` 에는 Publishable 키만)
- [ ] GitHub Organization → Settings → Authentication security → **2단계 인증 필수**
- [ ] 관리자 2명 이상 유지, 졸업·퇴직자 계정은 **사용 중지**
- [ ] (선택) 가입 스팸이 많아지면 Supabase Authentication → Attack Protection 에서 CAPTCHA 켜기

## Secret 키가 노출됐다면
Supabase → Project Settings → API Keys 에서 해당 키를 **즉시 폐기(revoke)하고 새로 발급**한 뒤, GitHub Secrets 의 `SUPABASE_SERVICE_KEY` 를 새 키로 바꾸세요.
