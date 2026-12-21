---
title: 갈매기 우편 웹 6단계 웹 레포 구축·보안 점검
summary: 12개 언어 소개·저널·/play/·/privacy/·/terms/·404와 CNAME을 만들고, 키트 v0.10.0 잠금과 check GREEN을 확인했으며, 외부 스크립트·링크·폼이 없음을 검증했다.
status: 완료(로컬)
owner: Matt·우편비행
updated: 2026-12-22
tags: F-046, gullpost-rest, g25, 웹, 보안점검
tabs: h2
---

> [!SUMMARY]
> - 커밋 `e2d0a1f`(브랜치 `feature/room-5298/095a1f`). `public/` 86개 파일, 정적 생성기 `scripts/build_site.py`.
> - 키트 `ipe_web_kit` v0.10.0(커밋 `4130403`)을 vendor + `ipe_web_kit.lock` 으로 넣었고, 매니페스트 해시가 잠금과 일치합니다.
> - 정식 `scripts/check.sh` → `GREEN`(kit verify OK · unittest 11개 OK · build --check 86개 일치).
> - 보안 점검: 외부 스크립트·외부 링크·폼/입력·화면 이메일 노출·CSS 외부 fetch 모두 0건. Critical/High 없음.
> - 원격 생성·push·DNS는 방장 담당이라 [미검증].

## 만든 것

| 경로 | 내용 |
|---|---|
| `/` 외 11개 언어 루트(`/ko/` … `/tr/`) | 게임 소개(히어로·노는 법·규칙·색 팔레트) |
| `/journal/` · `/journal/grandfathers-sky-route/` | 저널 목록 + 첫 글(12개 언어판) |
| `/play/` | 노는 법·점수표·출시 대기 안내(TestFlight) |
| `/privacy/` · `/terms/` | 언어별 처리방침·약관 + 회사 공통 문서 링크 |
| `/404.html` | 없음 안내 |
| `CNAME` | `gullpost.ipe.rest` |
| `robots.txt` · `sitemap.xml` · `llms.txt` | 검색·LLM 발견 |

- 언어: en(기본·루트)·ko·ja·zh-Hant·es·pt-BR·fr·de·id·th·vi·tr — 비영어는 `/{언어}/` 접두. canonical·hreflang 12개 + x-default 를 모든 페이지에 넣습니다.
- JSON-LD: 홈은 `VideoGame`+`MobileApplication`, 저널 글은 `BlogPosting`(킷 `journal.blogposting`).
- 화면 꾸밈은 7단계 몫이라 토큰·구조만 잡았습니다.

## 키트 잠금

- `vendor/ipe_web_kit/KIT_VERSION` = `v0.10.0 4130403de186463adea7c4187c73dfcb791ee6ce`.
- `vendor/ipe_web_kit.lock` = 같은 태그·커밋 + `manifest_sha256=89b0c2f2…aaa4`.
- `python3 vendor/ipe_web_kit/vendor.py verify .` → `ipe_web_kit vendor: OK` (매니페스트·스탬프 일치).

## 검사

| 검사 | 결과 |
|---|---|
| `bash scripts/check.sh` (커밋 e2d0a1f 클론) | **GREEN** — kit verify OK · unittest `Ran 11 tests … OK` · `Static output matches (86 files)` |

> 워크트리 안에서는 샌드박스가 `vendor/ipe_web_kit` 경로 쓰기를 막아 그 자리에 키트를 못 풀었습니다. 커밋을 워크트리 안 쓰기 가능한 경로에 클론해 정식 `check.sh`를 그대로 돌려 GREEN 을 확인했습니다(클론에서는 키트가 정상 체크아웃됩니다).

## 보안 점검 (🔒 6단계 후 점검)

`public/`·`scripts/`·`content/`·`assets/` 전수 스캔 결과입니다.

| 항목 | 결과 | 근거 |
|---|---|---|
| 외부 스크립트 | 0 | `<script src>` 는 `/assets/ipe-lang.js`·`/assets/language.js` 두 개 로컬뿐. 인라인 실행 스크립트 0(ld+json 데이터 블록만) |
| 외부 링크 | 0 | 모든 `<a href>` 가 사이트 안 또는 자사 `https://ipe.rest/...` 법적 URL. `target="_blank"` 0 |
| 폼·입력·iframe | 0 | `<form>`·`<input>`·`<iframe>`·`<object>`·`<embed>` 없음 |
| 이메일 노출 | 0 | `mailto:`·`tel:` 0(지원 페이지는 생성되지 않음) |
| 외부 CSS fetch | 0 | `url(...)` 에 data: 외 외부 호스트 없음(글꼴·이미지 모두 로컬) |
| 로컬 JS | 안전 | `assets/language.js` 는 `localStorage`+`URL` 리다이렉트만, `innerHTML`/`eval`/네트워크 0 |
| http(s) 참조 전체 | 자사·스펙만 | `gullpost.ipe.rest`·`ipe.rest`·`schema.org`(@context)·`w3.org`(XML 네임스페이스) |
| 배포 워크플로 | 최소 권한 | `.github/workflows/pages.yml` — `contents:read`·`pages:write`·`id-token:write`, 공식 `actions/*` 고정, 시크릿 0, `workflow_dispatch` |

- 판정: **Critical/High 없음.** 남은 것은 배포 후 실제 응답 [미검증]뿐.
- 정리 후보(보안 아님): `render_support()` 는 현재 어떤 라우트도 쓰지 않는 미사용 코드입니다(출력에 포함되지 않음). 다음 손질 때 제거 여지.

## 남은 것

- 원격 레포 생성·push, Pages 게시·DNS — 방장 담당.
- 정본 자리(`_ipe/foundry/F-046_gullpost/web/`)에 이 문서 옮기기 — 이번 턴에 그 자리가 읽기 전용이라 레포 `docs/` 에 둠.
- 7단계 꾸밈(디자인).
