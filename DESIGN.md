<!--
출처: getdesign.md — https://getdesign.md/mintlify/design-md (slug: mintlify, access: free)
가져온 방법: getdesign MCP `get_design` / `export_tokens(css-vars)`
-->

> **출처:** [getdesign.md · mintlify](https://getdesign.md/mintlify/design-md)에서 가져온 DESIGN.md입니다.
>
> **이 프로젝트에서는 `docs/UI_RULES.md`의 심사 로봇 규칙이 이 문서보다 우선한다.**

## Knowledge GPS 적용 규칙 (원문보다 우선)

아래 원문은 참고용 스타일 분석이다. Knowledge GPS는 원문에서 **스타일 토큰만** 가져온다(색, 글꼴 계열, 간격, 모서리, 그림자).

- **가져오지 않는 것:** 원본 사이트의 로고, 워드마크, 브랜드명, 고객사 로고 월, 일러스트(구름·로켓), 아이콘 세트, 마케팅 그라데이션 히어로, 후기 카드.
- **토큰 위치:** `frontend/src/shared/ui/tokens.css`. 화면 코드에서는 hex·px 값을 직접 쓰지 않고 `var(--…)`를 사용한다.
- **컴포넌트 위치:** `frontend/src/shared/ui/`. 사용 예시는 개발 모드 `/ui-kit` 페이지.
- **한글 글꼴:** Inter에는 한글 글리프가 없다. 글꼴 스택은 `Inter, Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", system-ui, sans-serif`.
- **상태 3색** (원문 의미 색 `brand-tag` / `brand-warn` / `brand-annotate`에서 파생). 글자는 진한 변형을 쓰고, 연한 배경과 함께 표시한다. 색만으로 구분하지 않고 **항상 텍스트 라벨을 함께 표시**한다.

  | 상태 enum | 라벨 | 기준 색 | 글자색 (연한 배경 대비) | 배경 |
  |---|---|---|---|---|
  | `unknown` | 학습 대기 | `#3772cf` | `#2a5aa6` (5.78:1) | `#e7eef9` |
  | `needs_learning` | 보완 필요 | `#c37d0d` | `#8a5508` (5.45:1) | `#f8efe2` |
  | `mastered` | 이해 완료 | `#1ba673` | `#11704d` (5.36:1) | `#e4f4ee` |
  | 오류 메시지 | — | `#d45656` | `#a83232` (5.73:1) | `#faebeb` |

- **민트 `brand-green`(#00d4a4)** 는 흰 배경 대비가 낮아 글자색으로 쓰지 않는다. 포커스 링과 강조 테두리에만 쓴다.
- **버튼:** 원문대로 알약 모양(`radius-full`)을 쓴다. 모바일(≤480px)에서는 높이를 44px 이상으로 키운다.
- **호버 전용 동작 금지:** 원문의 "no-hover policy"와 같다. 모든 동작은 클릭(버튼) 하나로 가능해야 한다.
- **드롭다운·select·커스텀 div 버튼 금지:** 원문에 탭·토글이 있어도 `ChoiceButtonGroup`(버튼 그룹)으로 대체한다. 자세한 내용은 `docs/UI_RULES.md`.

---

# 원문 (getdesign.md · mintlify)

```yaml
version: alpha
name: Mintlify-design-analysis
description: Mintlify presents documentation infrastructure with a dual-mode aesthetic — atmospheric sky-gradient marketing heroes (cloud illustration backdrops, soft cream-to-blue washes) paired with dense developer-grade documentation surfaces. The system uses Inter for UI prose, Geist Mono for code, and a signature Mintlify green ({colors.brand-green}) reserved for accent CTAs and active states. Black-pill primary buttons dominate marketing, white-on-dark inversions appear on dark hero bands, and a 3-column documentation layout (sidebar / prose / TOC) anchors the developer experience.

colors:
  primary: "#0a0a0a"
  on-primary: "#ffffff"
  brand-green: "#00d4a4"
  brand-green-deep: "#00b48a"
  brand-green-soft: "#7cebcb"
  brand-tag: "#3772cf"
  brand-warn: "#c37d0d"
  brand-annotate: "#1ba673"
  brand-error: "#d45656"
  brand-cursor: "#888888"
  hero-sky-from: "#87a8c8"
  hero-sky-to: "#f5e9d8"
  hero-dark-from: "#1a3d4a"
  hero-dark-to: "#2d5a4f"
  testimonial-orange: "#f55a3c"
  testimonial-orange-deep: "#cc3a1f"
  canvas: "#ffffff"
  canvas-dark: "#0a0a0a"
  surface: "#f7f7f7"
  surface-soft: "#fafafa"
  surface-code: "#1c1c1e"
  hairline: "#e5e5e5"
  hairline-soft: "#ededed"
  hairline-dark: "#1f1f1f"
  ink: "#0a0a0a"
  charcoal: "#1c1c1e"
  slate: "#3a3a3c"
  steel: "#5a5a5c"
  stone: "#888888"
  muted: "#a8a8aa"
  on-dark: "#ffffff"
  on-dark-muted: "#b3b3b3"

typography:
  hero-display:   { fontFamily: Inter, fontSize: 72px, fontWeight: 600, lineHeight: 1.05, letterSpacing: -2px }
  display-lg:     { fontFamily: Inter, fontSize: 56px, fontWeight: 600, lineHeight: 1.10, letterSpacing: -1.5px }
  heading-1:      { fontFamily: Inter, fontSize: 48px, fontWeight: 600, lineHeight: 1.10, letterSpacing: -1px }
  heading-2:      { fontFamily: Inter, fontSize: 36px, fontWeight: 600, lineHeight: 1.20, letterSpacing: -0.5px }
  heading-3:      { fontFamily: Inter, fontSize: 28px, fontWeight: 600, lineHeight: 1.25 }
  heading-4:      { fontFamily: Inter, fontSize: 22px, fontWeight: 600, lineHeight: 1.30 }
  heading-5:      { fontFamily: Inter, fontSize: 18px, fontWeight: 600, lineHeight: 1.40 }
  subtitle:       { fontFamily: Inter, fontSize: 18px, fontWeight: 400, lineHeight: 1.50 }
  body-md:        { fontFamily: Inter, fontSize: 16px, fontWeight: 400, lineHeight: 1.50 }
  body-md-medium: { fontFamily: Inter, fontSize: 16px, fontWeight: 500, lineHeight: 1.50 }
  body-sm:        { fontFamily: Inter, fontSize: 14px, fontWeight: 400, lineHeight: 1.50 }
  body-sm-medium: { fontFamily: Inter, fontSize: 14px, fontWeight: 500, lineHeight: 1.50 }
  caption:        { fontFamily: Inter, fontSize: 13px, fontWeight: 400, lineHeight: 1.40 }
  caption-bold:   { fontFamily: Inter, fontSize: 13px, fontWeight: 600, lineHeight: 1.40 }
  micro:          { fontFamily: Inter, fontSize: 12px, fontWeight: 500, lineHeight: 1.40 }
  micro-uppercase:{ fontFamily: Inter, fontSize: 11px, fontWeight: 600, lineHeight: 1.40, letterSpacing: 0.5px }
  button-md:      { fontFamily: Inter, fontSize: 14px, fontWeight: 500, lineHeight: 1.30 }
  code-md:        { fontFamily: Geist Mono, fontSize: 14px, fontWeight: 400, lineHeight: 1.50 }
  code-sm:        { fontFamily: Geist Mono, fontSize: 13px, fontWeight: 400, lineHeight: 1.40 }
  code-inline:    { fontFamily: Geist Mono, fontSize: 13px, fontWeight: 500, lineHeight: 1.30 }

rounded: { xs: 4px, sm: 6px, md: 8px, lg: 12px, xl: 16px, xxl: 24px, full: 9999px }

spacing:
  { xxs: 4px, xs: 8px, sm: 12px, md: 16px, lg: 20px, xl: 24px, xxl: 32px, xxxl: 40px,
    section-sm: 48px, section: 64px, section-lg: 96px, hero: 120px }

components:
  button-primary:          { backgroundColor: "{colors.primary}", textColor: "{colors.on-primary}", typography: "{typography.button-md}", rounded: "{rounded.full}", padding: "10px 20px" }
  button-primary-pressed:  { backgroundColor: "{colors.charcoal}", textColor: "{colors.on-primary}" }
  button-primary-disabled: { backgroundColor: "{colors.hairline}", textColor: "{colors.muted}" }
  button-accent-green:     { backgroundColor: "{colors.brand-green}", textColor: "{colors.primary}", typography: "{typography.button-md}", rounded: "{rounded.full}", padding: "10px 20px" }
  button-on-dark:          { backgroundColor: "{colors.on-dark}", textColor: "{colors.primary}", typography: "{typography.button-md}", rounded: "{rounded.full}", padding: "10px 20px" }
  button-secondary:        { backgroundColor: "transparent", textColor: "{colors.ink}", typography: "{typography.button-md}", rounded: "{rounded.full}", padding: "10px 20px", border: "1px solid {colors.hairline}" }
  button-ghost:            { backgroundColor: "transparent", textColor: "{colors.ink}", typography: "{typography.button-md}", rounded: "{rounded.md}", padding: "8px 12px" }
  button-link:             { backgroundColor: "transparent", textColor: "{colors.ink}", typography: "{typography.body-sm-medium}", padding: "0" }
  button-icon-circular:    { backgroundColor: "{colors.canvas}", textColor: "{colors.ink}", rounded: "{rounded.full}", size: 32px, border: "1px solid {colors.hairline}" }
  card-base:               { backgroundColor: "{colors.canvas}", rounded: "{rounded.lg}", padding: "{spacing.xl}", border: "1px solid {colors.hairline}" }
  card-feature:            { backgroundColor: "{colors.surface}", rounded: "{rounded.lg}", padding: "{spacing.xxl}" }
  pricing-card-featured:   { backgroundColor: "{colors.canvas}", rounded: "{rounded.lg}", padding: "{spacing.xxl}", border: "2px solid {colors.brand-green}", shadow: "rgba(0, 212, 164, 0.08) 0px 8px 24px" }
  text-input:              { backgroundColor: "{colors.canvas}", textColor: "{colors.ink}", typography: "{typography.body-md}", rounded: "{rounded.md}", padding: "{spacing.sm} {spacing.md}", border: "1px solid {colors.hairline}", height: 40px }
  text-input-focused:      { backgroundColor: "{colors.canvas}", textColor: "{colors.ink}", border: "2px solid {colors.brand-green}" }
  segmented-tab:           { backgroundColor: "transparent", textColor: "{colors.steel}", typography: "{typography.body-sm-medium}", padding: "{spacing.sm} {spacing.md}", border: "0 0 2px transparent solid" }
  segmented-tab-active:    { backgroundColor: "transparent", textColor: "{colors.ink}", typography: "{typography.body-sm-medium}", border: "0 0 2px {colors.ink} solid" }
  pill-tab:                { backgroundColor: "{colors.canvas}", textColor: "{colors.steel}", typography: "{typography.body-sm-medium}", rounded: "{rounded.full}", padding: "8px 16px", border: "1px solid {colors.hairline}" }
  pill-tab-active:         { backgroundColor: "{colors.primary}", textColor: "{colors.on-primary}", rounded: "{rounded.full}", border: "1px solid {colors.primary}" }
  badge-required:          { backgroundColor: "{colors.brand-error}", textColor: "{colors.on-dark}", typography: "{typography.micro-uppercase}", rounded: "{rounded.sm}", padding: "2px 6px" }
  badge-type:              { backgroundColor: "{colors.surface}", textColor: "{colors.steel}", typography: "{typography.code-sm}", rounded: "{rounded.sm}", padding: "2px 6px" }
  badge-tag:               { backgroundColor: "rgba(55, 114, 207, 0.15)", textColor: "{colors.brand-tag}", typography: "{typography.caption-bold}", rounded: "{rounded.sm}", padding: "2px 8px" }
  code-block:              { backgroundColor: "{colors.surface-code}", textColor: "{colors.on-dark}", typography: "{typography.code-md}", rounded: "{rounded.md}", padding: "{spacing.md}" }
  code-inline:             { backgroundColor: "{colors.surface}", textColor: "{colors.charcoal}", typography: "{typography.code-inline}", rounded: "{rounded.xs}", padding: "2px 6px", border: "1px solid {colors.hairline}" }
  property-row:            { backgroundColor: "transparent", textColor: "{colors.ink}", typography: "{typography.body-sm}", padding: "{spacing.md} 0", border: "0 0 1px {colors.hairline-soft} solid" }
  faq-accordion-item:      { backgroundColor: "{colors.canvas}", rounded: "{rounded.md}", padding: "{spacing.xl}", border: "1px solid {colors.hairline-soft}" }
```

(원문의 마케팅 전용 컴포넌트 — hero band, 후기 카드, 로고 월, 푸터, 가격표 카드 — 는 이 프로젝트에서 쓰지 않으므로 생략했다. 전체 원문은 출처 링크에서 볼 수 있다.)

## Overview

Mintlify positions itself at the intersection of polished marketing presentation and developer-grade documentation density. Deeper surfaces (pricing comparison, live documentation pages) collapse into dense, high-information layouts where Inter body type carries 14–16px copy across long-form prose, syntax-highlighted code blocks, and 3-column documentation grids.

The signature mint green ({colors.brand-green}) appears sparingly but decisively — on accent buttons, checkmark icons inside feature lists, featured borders, and active state indicators. Black-pill primary buttons dominate the flow. Inter (body, headings) pairs with Geist Mono (code blocks, inline references, type signatures).

**Key Characteristics:**
- Mint green ({colors.brand-green}) reserved for accent CTAs, active states, and confirmations
- Black-pill primary buttons ({colors.primary} + `{rounded.full}`)
- Inter for all UI prose; Geist Mono for code
- Dense 14–16px body type with 1.50 line-height for long-form reading
- Tightly-controlled radius scale: cards `{rounded.lg}` (12px), pill buttons `{rounded.full}`

## Colors

### Brand & Accent
- **Mint** ({colors.brand-green}): accent CTA, checkmarks, featured border, active indicator.
- **Deep Mint** ({colors.brand-green-deep}): pressed/active variant.
- **Soft Mint** ({colors.brand-green-soft}): subtle background tint for success states.
- **Tag** ({colors.brand-tag}): documentation tag and reference color.
- **Annotate** ({colors.brand-annotate}): inline annotation green.
- **Warn** ({colors.brand-warn}): warning highlight (deprecated, caution).
- **Error** ({colors.brand-error}): required-field labels and error highlight.

### Surface
- **Canvas** ({colors.canvas}): primary page and card background.
- **Surface** ({colors.surface}): subtle section backgrounds, code-inline background, active sidebar row.
- **Surface Soft** ({colors.surface-soft}): quieter section backgrounds.
- **Surface Code** ({colors.surface-code}): dark code-block wrapper.
- **Hairline** ({colors.hairline}) / **Hairline Soft** ({colors.hairline-soft}): 1px borders and dividers.

### Text
- **Ink** ({colors.ink}): headlines and CTA text.
- **Charcoal** ({colors.charcoal}): body text.
- **Slate** ({colors.slate}): secondary text and metadata.
- **Steel** ({colors.steel}): tertiary text, table headers, inactive items.
- **Stone** ({colors.stone}): captions, muted labels.
- **Muted** ({colors.muted}): de-emphasized and disabled text.

## Typography

**Inter** (primary) for every UI surface. **Geist Mono** for code. No italics — emphasis comes from weight (500/600), color shift, or background highlighting.

### Principles
- Negative letter-spacing grows with size; smaller headings relax to 0.
- **Documentation-grade body** (1.50 line-height on 14–16px) for comfortable long-form reading.
- Never reduce documentation line-height below 1.50.

## Layout

- **Base unit**: 4px (8px primary increment).
- Card internal padding: `{spacing.xl}` (24px) compact, `{spacing.xxl}` (32px) for panels.
- Documentation surfaces use `{spacing.xxl}` (32px) between subsections; table rows pack to `{spacing.md}` (16px).
- Documentation prose column ≈ 720px max-width.

## Elevation & Depth

| Level | Treatment | Use |
|---|---|---|
| 0 (flat) | No shadow; `{colors.hairline}` border | Default cards, rows, inputs |
| 1 (subtle) | `rgba(0, 0, 0, 0.04) 0px 1px 2px 0px` | Highlights |
| 2 (card) | `rgba(0, 0, 0, 0.08) 0px 4px 12px 0px` | Feature cards |
| 4 (brand-tinted) | `rgba(0, 212, 164, 0.08) 0px 8px 24px` | Featured item glow |

## Shapes

| Token | Value | Use |
|---|---|---|
| `{rounded.xs}` | 4px | Inline code chips, micro tags |
| `{rounded.sm}` | 6px | Nav items, type badges |
| `{rounded.md}` | 8px | Inputs, code blocks, secondary cards |
| `{rounded.lg}` | 12px | Standard cards |
| `{rounded.xl}` | 16px | Larger panels |
| `{rounded.full}` | 9999px | All buttons, pill tabs, badges |

## Components

> Per the no-hover policy, hover states are NOT documented. Default and pressed/active states only.

- **`button-primary`** — black pill; pressed → `{colors.charcoal}`; disabled → `{colors.hairline}` bg + `{colors.muted}` text.
- **`button-secondary`** — transparent, `{colors.ink}` text, 1px `{colors.hairline}` border, pill.
- **`button-ghost`** — transparent, `{rounded.md}`, `8px 12px`.
- **`card-base`** — canvas, `{rounded.lg}`, `{spacing.xl}` padding, hairline border.
- **`text-input`** — canvas, hairline border, `{rounded.md}`, 40px height; focused → 2px `{colors.brand-green}` border.
- **`pill-tab` / `pill-tab-active`** — inactive: canvas + steel text + hairline; active: primary bg + on-primary text.
- **`badge-tag`** — tinted tag background, `{typography.caption-bold}`, `{rounded.sm}`.
- **`property-row`** — transparent, `{typography.body-sm}`, `{spacing.md} 0` padding, bottom hairline-soft border.

## Do's and Don'ts

### Do
- Reserve `{colors.brand-green}` for accent CTAs and active state indicators only.
- Use `{colors.primary}` (black) as the dominant CTA on light backgrounds.
- Apply `{rounded.full}` to every button and pill.
- Apply `{rounded.lg}` (12px) consistently on cards; `{rounded.md}` (8px) on compact UI.
- Keep prose at `{typography.body-md}` (16px) with 1.50 line-height.

### Don't
- Don't use `{colors.brand-green}` on body text or large surfaces.
- Don't introduce additional accent colors beyond mint, tag-blue, warn, annotate and error-red.
- Don't apply heavy shadows on flat cards.
- Don't reduce line-height below 1.50.

## Responsive Behavior

| Name | Width | Key Changes |
|---|---|---|
| Mobile (small) | < 480px | Single column. Headings scale down. Cards stack 1-up. |
| Mobile (large) | 480 – 767px | Tiles may render 2-up. |
| Tablet | 768 – 1023px | 2-column grids. |
| Desktop | ≥ 1024px | Full layout. |

### Touch Targets
- Pill buttons render at 36–40px height — bump to 44px on mobile via padding.
- Form inputs render at 40px height; bump to 44px on mobile.
