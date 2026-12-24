# ERP 교육 랜딩페이지 설정

`site/`가 공개되는 파일 전부다. `/`는 ERP 교육, `/excel/`은 AI 엑셀 워크숍, `/privacy/`는 개인정보처리방침이다. 신청은 `worker/index.js`의 `/api/apply`가 받는다.

## 1. 신청 내역 저장소 (D1)

```
npx wrangler d1 create erp-applications
```

출력된 `database_id`를 `wrangler.jsonc`의 `d1_databases`에 넣고 주석을 푼 다음 표를 만든다.

```
npx wrangler d1 migrations apply erp-applications --remote
```

저장소가 없어도 신청은 이메일이나 문자로 전달된다. 다만 내역이 남지 않는다.

## 2. 메일과 알림톡 키

room.letscoding.kr(LecoRoom)에서 쓰는 값을 그대로 쓸 수 있다. 값은 저장소에 적지 말고 아래 명령으로 등록한다.

| 이름 | 내용 |
| --- | --- |
| `RESEND_API_KEY` | Resend 키 |
| `MAIL_FROM` | 보내는 주소. LecoRoom의 `QUOTE_FROM`처럼 Resend에서 인증한 도메인이어야 한다 |
| `SOLAPI_API_KEY`, `SOLAPI_API_SECRET` | 솔라피 키 |
| `SOLAPI_SENDER` | 솔라피에 등록한 발신번호 |
| `SOLAPI_PF_ID` | 알림톡을 보낼 카카오톡 채널의 pfId |
| `SOLAPI_APPLY_TEMPLATE_ID` | 신청자용 템플릿 ID |
| `SOLAPI_ADMIN_TEMPLATE_ID` | 관리자용 템플릿 ID |

```
npx wrangler secret put RESEND_API_KEY
```

`SOLAPI_PF_ID`와 템플릿 ID가 비어 있으면 같은 내용을 문자로 보낸다. 템플릿 승인을 기다리지 않고 먼저 열 수 있다.

관리자 이메일과 전화번호는 `wrangler.jsonc`의 `ADMIN_EMAIL`, `ADMIN_PHONE`에서 바꾼다.

## 3. 알림톡 템플릿 문안

변수 이름이 코드와 같아야 한다.

신청자용

```
[렛츠코딩] 교육 신청 접수

#{회사명} #{담당자}님, ERP 직접 구축 교육 신청이 접수되었습니다.

- 접수번호: #{접수번호}
- 희망 날짜: #{희망날짜}
- 교육 장소: #{교육장소}

일정 확인을 위해 곧 연락드리겠습니다.
문의: 010-5679-0072
```

관리자용

```
[렛츠코딩] 새 교육 신청

#{회사명} #{담당자}

- 연락처: #{연락처}
- 희망 날짜: #{희망날짜}
- 교육 장소: #{교육장소}
- 접수번호: #{접수번호}
```

## 4. 확인과 배포

```
npm install
npm test
npx wrangler dev
npx wrangler deploy
```

배포한 뒤 본인 번호로 한 번 신청해 이메일, 관리자 알림, 신청자 알림 세 가지가 오는지 확인한다.

## 5. 남은 운영 작업

- 개인정보처리방침의 보유 기간은 1년이다. 1년이 지난 신청은 지운다.
  `DELETE FROM applications WHERE created_at < datetime('now','-1 year');`
- 3D 교실을 페이지 안에 직접 넣으려면 LecoRoom의 `public/_headers`에서 `frame-ancestors`에 `https://ai.letscoding.kr`을 추가해야 한다. 지금은 새 창으로 연다.
