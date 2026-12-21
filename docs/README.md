---
title: 갈매기 우편 웹 (gullpost.ipe.rest)
summary: 웹 레포 gullpost-rest 의 문서 자리 — 12개 언어 소개·저널·정책 페이지와 배포 구성을 여기에 둡니다.
status: 초안
owner: Matt·우편비행
updated: 2026-12-22
tags: F-046, gullpost-rest, 웹, g25
---

> [!SUMMARY]
> - 레포 `gullpost-rest` (GitHub Pages · CNAME `gullpost.ipe.rest`), `ipe_web_kit` v0.10.0 vendor.
> - 12개 언어(en·ko·ja·zh-Hant·es·pt-BR·fr·de·id·th·vi·tr) 소개·저널(목록+첫 글)·`/play/`(출시 대기)·`/privacy/`·`/terms/`·404, 정적 생성으로 만듭니다.
> - 이 폴더는 레포 안 사본입니다. 정본 자리(`_ipe/foundry/F-046_gullpost/web/`)에는 방장이 옮겨 둡니다.

## 구조

| 자리 | 무엇 |
|---|---|
| `content/copy.json` | 12개 언어 화면 문구(같은 키 집합) |
| `content/journal.json` | 저널 글(12개 언어판, url·copy_review=iris) |
| `content/legal.json` | 처리방침·약관 문구(12개 언어) |
| `scripts/build_site.py` | 정적 생성기 — `public/` 86개 파일, `--check` 드리프트 검사 |
| `scripts/check.sh` | kit verify · unittest · build --check |
| `tests/test_site.py` | 페이지·SEO·언어·법적 페이지 검사 |
| `assets/` | `gullpost.css`·`language.js`·`design/*`(토큰·SVG) |
| `.github/workflows/pages.yml` | `public/` → GitHub Pages 배포 |
| `vendor/ipe_web_kit/` | 키트 v0.10.0(고치지 않음) + `ipe_web_kit.lock` |

## 할 일

- [ ] 정본 자리(`_ipe/foundry/F-046_gullpost/web/`)에 이 문서 옮기기 (방장)
- [ ] 원격 레포 생성·push (방장)
- [ ] `gullpost.ipe.rest` DNS·Pages 게시 확인 (CNAME 은 Davy)
- [ ] 7단계 꾸밈(디자인)
