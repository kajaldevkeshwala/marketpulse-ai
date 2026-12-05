---
name: liquid-glass-ui
description: Apply Apple-inspired liquid-glass visual language to web and Streamlit interfaces using layered translucency, blur, rim highlights, rounded/pill geometry, and restrained motion. Use when upgrading an existing UI without changing its data or business logic.
metadata:
  short-description: Add liquid-glass UI styling safely
---

# Liquid Glass UI

Use the visual ideas from `dashersw/liquid-glass-js` (MIT-licensed): rounded, circle, and pill shapes; translucent tint layers; backdrop blur; subtle edge/rim highlights; nested glass surfaces; and restrained transitions.

## Safe application workflow

- Preserve existing layout, data flow, accessibility labels, and interaction semantics.
- Prefer CSS glass surfaces for Streamlit and other server-rendered UIs. Do not add WebGL or a browser-side canvas unless the host application already supports it.
- Use a dark base with a restrained accent color, translucent panels, a fine border, and a soft shadow. Avoid opaque white “frosted” cards.
- Keep blur and animation modest: `backdrop-filter: blur(12–18px)`, low-opacity gradients, and short hover transitions. Provide a readable fallback when backdrop filtering is unavailable.
- Use a small number of semantic classes (`glass-panel`, `glass-control`, `glass-pill`) instead of broad selectors that can break framework icons or controls.
- Never style all `span` elements globally; component libraries often use spans for icon fonts.
- Verify compact and wide layouts after the change, and run the application’s existing tests.

## Source reference

The design reference is the public MIT-licensed repository:
https://github.com/dashersw/liquid-glass-js

Its README describes the core concepts and APIs. The skill adapts those concepts to CSS-compatible surfaces rather than copying the repository’s WebGL implementation into Streamlit.
