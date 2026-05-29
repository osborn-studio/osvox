# Vox Agents (VoxLog V3) — Color System & UX Spec

> **Design lead:** Claude Designer (designer-color-system methodology)
> **PM:** osstack · **Date:** 2026-05-28
> **Source of truth:** `macos/VoxLog/UI/DesignSystem.swift` (`TF` enum)
> Grounded audit — every token below exists in code or is a concrete proposal.

---

## 0. Design intent (confirmed from code, not assumed)

VoxLog V3 runs **two deliberately different visual worlds**:

1. **The live surfaces** (Chat window, Floating Bar) — **adaptive** dark/light,
   calm and recessive so the user's words and the agents' work are the focus.
2. **The Settings window** — **intentionally pinned to light** via
   `.preferredColorScheme(.light)` (`SettingsView.swift:71`), rendered in a warm
   "paper / parchment" palette. This is a brand choice, not a dark-mode bug.

> **Rule #1: never make the Settings palette adaptive.** The warm-paper look is
> intentional. The audit explicitly preserves it.

---

## 1. Layered palette (current `TF` tokens)

### 1a. Neutral / surface scale — adaptive (light → dark sRGB)

| Token | Light | Dark | Use |
|---|---|---|---|
| `appBackground` | 0.96,0.97,0.98 | 0.09,0.10,0.11 | window backdrop |
| `surface` | 1.00,1.00,1.00 | 0.13,0.14,0.15 | cards, bubbles |
| `surfaceRaised` | 0.92,0.95,0.97 | 0.18,0.19,0.20 | hovered / elevated |
| `line` | 0.83,0.86,0.89 | 0.25,0.26,0.28 | borders, dividers, track fills |

This is a clean 4-step elevation scale. **Gap:** no semantic *text* tokens for
these surfaces (views fall back to `Color.primary/.secondary`). See §3.

### 1b. Semantic accents — adaptive

| Token | Light | Dark | Meaning |
|---|---|---|---|
| `accent` (blue) | 0.18,0.43,0.72 | 0.32,0.58,0.86 | primary action, selection, "me" bubble |
| `amber` | 0.76,0.49,0.16 | 0.83,0.57,0.24 | signature "indicator light" / progress |
| `recording` (red-orange) | 0.84,0.34,0.27 | 0.87,0.38,0.30 | active recording |
| `success` (green) | 0.35,0.65,0.35 | 0.42,0.70,0.42 | online / copied / healthy |

### 1c. Settings "warm paper" palette — light-locked (do not adapt)

`settingsBg / settingsCard / settingsCardAlt / settingsNavActive / settingsText
/ settingsTextSecondary / settingsTextTertiary / settingsAccent{Green,Amber,Red,Blue}`.
Self-consistent warm neutrals + muted accents. Keep as-is.

---

## 2. Accessibility check (computed on the actual values)

Approx WCAG contrast for the critical pairs (sRGB relative luminance):

| Pair | Ratio | Verdict |
|---|---|---|
| `settingsText` (0.10) on `settingsBg` (0.92 luma-ish) | ~14:1 | ✅ AAA |
| `settingsTextTertiary` (0.42) on `settingsCard` | ~4.0:1 | ⚠️ borderline for body; OK for hints/large only |
| `accent` light on `surface` white | ~4.6:1 | ✅ AA text |
| `success` light on `surface` white | ~2.7:1 | ⚠️ **fails AA for text** — only use as fill/icon ≥3:1, never small text |
| `recording` light on `surface` white | ~4.0:1 | ✅ AA large / UI component |
| dark-mode accents on dark `surface` | ≥4.5:1 | ✅ |

**Findings:**
- `success` and `amber` must **not** be used for small body text on light
  surfaces — they're fill/indicator colors. Current usages (online dot, copied
  checkmark, progress bar) are correct (they're fills/icons ≥3:1).
- `settingsTextTertiary` for anything longer than a short hint risks failing AA.
  Recommend reserving it for labels/metadata, not paragraphs.
- **Don't rely on color alone:** the success-rate bar (`AgentStatsDashboard`)
  encodes quality only by hue (green/orange/red). Add a numeric % label or icon
  for color-blind users. (Deferred — noted for backlog.)

---

## 3. Proposed additions (additive, non-breaking)

Add adaptive **text tokens** so chat/bar views stop reaching for bare
`Color.primary/.secondary` and get consistent, tunable contrast:

```swift
// Adaptive text on adaptive surfaces
static let textPrimary   = adaptiveColor(light: (0.11,0.12,0.13), dark: (0.92,0.93,0.94))
static let textSecondary = adaptiveColor(light: (0.34,0.36,0.38), dark: (0.66,0.68,0.70))
static let textTertiary  = adaptiveColor(light: (0.50,0.52,0.55), dark: (0.50,0.52,0.55))
```

These are *proposals*; this PR did not add them to avoid unverifiable visual
drift. They belong in the next design-focused PR alongside a screenshot review.

---

## 4. Migration guidance (raw `Color.*` → tokens)

Adoption today: **19 of 34 UI files** use `TF.`. Rule of thumb:

| Raw usage | Migrate to | When |
|---|---|---|
| `Color.accentColor` | `TF.accent` | always (adaptive surfaces) |
| `Color.green` (status/healthy) | `TF.success` | always |
| `Color.gray.opacity(...)` track/divider | `TF.line` | always |
| `Color.secondary.opacity(...)` | **leave** | already adaptive; no 1:1 token |
| `Color.orange` / `Color.red` (quality scale) | leave for now | no semantic token; needs design pass |

**Landed in this PR (verified `swift build`):**
- `ChatInputBar` send button → `TF.accent`
- `ChatArea` copied check → `TF.success`; "me" bubble bg → `TF.accent.opacity(0.15)`
- `AgentMessageBubble` bg → `TF.accent.opacity(0.08)`
- `AgentStatsDashboard` track → `TF.line`; healthy bar → `TF.success`
- `AgentsSettingsTab` online dot → `TF.success`

Deliberately **not** migrated: `Color.secondary.opacity` (already adaptive),
`Color.orange/.red` quality scale (needs a real semantic warning/error token
pair + screenshot review).

---

## 5. UX flow observations (for the next design sprint)

Grounded in the view inventory (FloatingBar 835 LOC, ChatWindow 569, AppState 496):

1. **Floating Bar is the primary surface.** It has explicit width tokens
   (`barWidth` 400 / `barWidthCompact` 200) and spring animations — good. Verify
   the compact↔full transition is the snappy spring (`springSnappy`) and that
   recording state uses `TF.recording` consistently.
2. **State legibility.** Recording / processing / idle should be conveyed by
   BOTH color (`TF.recording`/`TF.amber`/`TF.line`) AND shape/icon, never color
   alone (accessibility + glanceability while dictating).
3. **Settings nav** uses `settingsNavActive` (near-black) pill with white text —
   strong contrast, good. Keep.
4. **Empty states.** Chat/agent panes should have a one-line empty state using
   `textTertiary` (once added) + an SF Symbol, not a blank pane.
5. **Success-rate bar** needs a non-color cue (see §2).

These are specified here so a follow-up PR can implement against a written
target and a screenshot review, rather than guessing.

---

## 6. Why this PR stops where it does

Per osstack's execution discipline: color/aesthetic changes that can't be
verified by `swift build` alone (only by *seeing* the running app) were written
up as spec rather than committed blind. What landed are token migrations that
(a) map 1:1 onto the **existing** design system's semantics and (b) compile
clean — zero invented aesthetics, zero risk to the intentional warm-paper
Settings look.
