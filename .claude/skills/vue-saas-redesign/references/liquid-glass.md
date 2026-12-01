# Liquid glass: how it works and how not to ruin it

Read this before restyling views. The theme in `assets/glass-theme.css` already follows these rules. This file explains them, so you can apply them to view-specific styles the theme doesn't cover.

## What makes it look like glass

The effect has four ingredients. Leaving any one out makes it look like a washed-out white box instead of glass.

1. **Something colorful behind it.** `body::before` paints large, soft color blobs on a fixed layer. Blur over a flat gray background does nothing visible. If the app has a brand color, tint one or two blobs toward it, but keep them soft (alpha 0.2–0.35).
2. **Translucency plus blur.** Use `background: rgba(255,255,255,0.45–0.8)` with `backdrop-filter: blur(16–28px) saturate(160–200%)`. The saturation boost keeps colors behind the glass lively instead of muddy.
3. **A bright edge.** A 1px semi-white border and an `inset 0 1px 0` white highlight on the top edge. This catches the light and is the single biggest difference between glass and a semi-transparent rectangle.
4. **Soft depth.** Use a large, low-opacity, slightly negative-spread outer shadow. Avoid hard, dark shadows: they read as heavy, old-style UI.

## Surface tiers: pick by what sits on top

| Tier | Token | Use for |
|---|---|---|
| Thin (0.45) | `--surface-thin` | Sticky toolbar, decorative chips, large hero areas with little text |
| Regular (0.62) | `--surface` | Cards, stat tiles, chart panels |
| Strong (0.78) | `--surface-strong` | Sidebar, inputs, buttons, dropdowns, modals |
| Solid (0.92) | `--surface-solid` | Tables, long forms, code, anything with dense small text |

The rule of thumb: **the more text, and the smaller the text, the more opaque the surface.** Glass is for structure and atmosphere. Data has to stay readable, which is why tables sit on a near-solid surface inside a glass card.

## Readability

- Keep body text dark slate (`--text`, `--text-secondary`). Light text on light glass fails contrast as soon as a bright blob drifts behind it.
- Muted text (`--text-muted`, #64748b) is the lightest gray you should put on regular glass. Don't go lighter for labels.
- Status colors use the darker shades (`#059669`, `#c2410c`, `#dc2626`), not the bright 400–500 shades, so they keep WCAG AA contrast on translucent white.
- Check text that sits over the brightest blob area, usually the top corners of the page. If it's hard to read there, raise that surface's opacity rather than darkening the text.
- Colored badges use a soft tinted background with the strong color as text. Never put white text on a pale tint.

## Performance limits

`backdrop-filter` makes the browser re-render the layer behind the element on every scroll frame, so the cost grows with the number of blurred elements and the area they cover.

- Blur **containers**, not repeated children. Blur a card, not each table row or list item. A 250-row table with blurred rows will stutter.
- Don't nest blurred elements more than about two deep. A blurred button inside a blurred card inside a blurred panel multiplies the cost and barely changes the look. Inner elements can use a plain translucent background without `backdrop-filter`.
- Keep the background layer `position: fixed`, so it doesn't repaint while scrolling.
- Animate `transform` and `opacity` only. Animating `backdrop-filter`, `box-shadow` size or blur radius is expensive.

## Fallbacks and accessibility

- `@supports not (backdrop-filter...)`: switch to `--surface-solid`. Translucency without blur looks muddy, so commit to opaque instead.
- `prefers-reduced-transparency: reduce`: near-opaque surfaces and a faded background. The theme already handles this.
- `prefers-reduced-motion`: transitions effectively off. The theme already handles this.
- Focus rings (`:focus-visible`) must stay clearly visible on glass. The theme uses a 2px accent outline; don't remove it in view styles.

## Restyling an existing view: checklist

When going through a view's `<style scoped>`:

- `background: white | #fff | #ffffff | #f8fafc` on panels → a glass class or `var(--surface*)` (pick the tier using the table above)
- `border: 1px solid #e2e8f0` → `var(--glass-border)` on glass panels, `var(--glass-border-subtle)` for inner dividers
- `border-radius: 4–10px` on panels → `var(--radius-lg)`; on inputs and buttons → `var(--radius-md)`
- Hard-coded `padding`/`margin`/`gap` → the nearest `--space-*` step
- Chart `fill`/`stroke` hex values → `var(--chart-*)`, keeping any meaning (red for decline, green for growth) via the status tokens
- Gray backgrounds on table headers → `var(--surface-sunken)`
- `box-shadow` with dark or hard values → `var(--shadow-sm | md | lg)`
- Old focus styles that set `outline: none` without a replacement → remove them, so the theme's focus ring shows
