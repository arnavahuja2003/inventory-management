---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a light, frosted "liquid glass" theme, a vertical navigation sidebar on the left in place of a top nav bar, a consistent spacing scale, and a polished, professional finish across every view. Use this skill whenever the user wants to modernize, restyle, reskin, refresh or "make professional" a Vue app's look, move navigation into a sidebar, add a glass / glassmorphism / frosted / Apple-style Liquid Glass theme, or make a Vue dashboard or admin panel look like a modern SaaS product, even if they don't say "redesign" or name every part.
---

# Vue SaaS Redesign (Liquid Glass)

Turn an existing Vue 3 app into a modern SaaS interface:

- a fixed, collapsible **left sidebar** instead of a top nav bar
- a light, frosted **liquid glass** theme
- one **spacing and type scale** used everywhere
- every view restyled to match

This is a visual redesign. Routes, data loading, state, i18n keys, API calls and component behavior stay exactly as they are. A user should be able to click through the app afterward and find that everything still works, only better looking.

Bundled files (read them when you reach the step that needs them):

- `assets/glass-theme.css`: design tokens, background, glass surfaces and restyled base elements. Copy it into the app.
- `assets/AppSidebar.vue`: sidebar component (collapse, mobile drawer, active state, accessible). Adapt it to the app.
- `references/liquid-glass.md`: how the glass effect works, readability rules, performance limits and fallbacks. Read it before restyling views.

## Step 1: Audit before touching anything

A redesign that breaks a project's conventions or loses a nav item is worse than no redesign, so start by learning the app. Find and read:

1. **Project rules.** Read `CLAUDE.md` files (root and client folder), `.claude/agents/`, and lint and format configs. Follow them over this skill where they conflict. Examples:
   - a "no emojis" rule
   - a required subagent for `.vue` edits: delegate to it if it exists in the session, and if it doesn't, follow its written guidance yourself and say so
   - an existing brand palette
2. **Entry and routing.** Find `main.js`/`main.ts` and the router. List every route, so the sidebar covers all of them, including any that exist but aren't in the current nav (mention those to the user; don't silently add them).
3. **The current shell.** Usually `App.vue`. Note:
   - the top nav markup and how it marks the active link
   - nav labels (literal strings or `t('...')` keys)
   - anything else living in the header: logo, search, language switcher, profile menu, notifications, filter bars
   
   Every one of these needs a new home.
4. **Styling system.**
   - Global CSS (often in `App.vue` or `style.css`): shared classes such as `.card`, `.badge`, `table`, `.btn`, form inputs.
   - Whether there's Tailwind, a UI library (Vuetify, Element Plus, PrimeVue, Naive UI) or plain CSS.
   - Hard-coded colors (`white`, `#fff`, hex values) in scoped view styles, because those will fight the glass.
5. **Views and components.** Skim each view's template and `<style scoped>` block to see which shared classes it uses and what it restyles locally. Charts drawn in SVG often have hard-coded fills.

Summarize what you found in a few lines for the user: routes, header items and where each will go, styling approach, and anything risky. If the app uses a component library, say that you'll theme it through its own theming API or CSS variables rather than fighting its internals.

## Step 2: Install the theme

1. Copy `assets/glass-theme.css` into the app, for example `src/styles/glass-theme.css`, and import it once in `main.js` **before** other global styles load, so existing globals can be replaced cleanly.
2. Set the accent color. If the project has a brand or primary color, put it in `--accent` (and `--accent-strong` and `--accent-soft`). Otherwise keep the default blue. The glass look comes from the surfaces and background, not from a new brand color, so respecting the existing brand keeps the app recognisable.
3. Remove or replace the old global rules that the theme now covers: body background, `.card`, tables, badges, buttons, inputs. Don't leave two definitions competing.
   - If view code depends on an old global class name such as `.stat-card` or `.card-title`, keep the name and restyle it with the theme tokens. Don't rename classes across the codebase.
   - Use the shared class names from `glass-theme.css` when the app has no equivalent.

## Step 3: Replace the top nav with the sidebar

Use `assets/AppSidebar.vue` as the starting point. Match the project's component style: if the other components use `export default { setup() }`, convert it rather than introducing `<script setup>` as the odd one out.

**Layout.** The root becomes a two-column CSS grid: sidebar and main area.
- The sidebar is `position: sticky` at full viewport height, and only the main area scrolls.
- Below 1024px the sidebar becomes an off-canvas drawer opened by a menu button in a slim mobile top bar.
- The skeleton and its classes are in `glass-theme.css` (`.app-shell`, `.app-main`, `.app-topbar`).

**Nav items.** Build the item list from what the old nav rendered, in the same order and with the same labels:
- If labels went through `t('nav.x')`, keep calling `t` so language switching still works.
- Group items under small section labels (for example "Operations" and "Insights") only if the app has more than about six items and the grouping is obvious. Add any new label to every locale file.

**Icons.** Use the icon set the app already has, if any. Otherwise use the inline SVG paths in `AppSidebar.vue`, which need no dependency. Pick the closest icon for each item. Never use emojis as icons: they render inconsistently across operating systems and look amateur in a SaaS product.

**Active state.** Use the router's own active classes (`router-link-active`, `router-link-exact-active`) and `aria-current="page"`, instead of re-implementing path comparisons. The home route `/` needs exact matching, or it will always look active.

**Header contents.** Move the old header items into the new layout:
- **Logo or brand:** at the top of the sidebar. When collapsed, show only the logo mark or initials.
- **Profile menu, language switcher, theme or account controls:** in the sidebar footer. Make sure dropdowns open upward or sideways and aren't clipped by the sidebar's `overflow`.
- **Page-level toolbars (filter bars, search, breadcrumbs, date pickers):** in a sticky glass toolbar at the top of the main area, not in the sidebar. They act on the content, so they belong next to it.
- **Global actions** such as a tasks or notifications button: in a sticky glass toolbar or the sidebar footer. Choose whichever keeps them one click away.

**Collapse.** A collapse toggle shrinks the sidebar to icons only, and the choice is kept in `localStorage`.
- In collapsed mode, labels become `title` tooltips and `aria-label`s, so the items stay understandable.
- The mobile drawer closes on route change, on backdrop click and on Escape, and returns focus to the menu button.

## Step 4: Restyle every view

Go through views one at a time. For each one:

1. **Replace hard-coded surfaces.** Turn `background: white` / `#fff` / `#f8fafc` on cards, panels and modals into the glass classes or tokens (`.glass`, `var(--surface-*)`). Leave a solid surface where the reference says glass hurts readability, such as dense tables and long forms.
2. **Replace ad-hoc spacing with the scale** (`--space-1` … `--space-12`): page padding, card padding, gaps between cards, table cell padding. Consistent rhythm is most of what makes an interface look professional.
3. **Typography.**
   - Use one page title style (`.page-header`), one card title style and one muted label style.
   - Remove stray font sizes that are only slightly different from the scale.
   - Use `font-variant-numeric: tabular-nums` on numeric columns and KPI values so digits line up.
4. **Components.**
   - Buttons use `.btn` / `.btn-primary` / `.btn-ghost`.
   - Inputs, selects and range sliders use the themed base styles.
   - Badges keep their meaning (success, warning, danger, info) with the themed colors.
   - Modals get a strong glass panel over a blurred scrim.
5. **Charts.**
   - Point SVG fills and strokes at the chart tokens (`--chart-1` … `--chart-6`).
   - Make gridlines and axis text visible against the translucent card.
   - Keep any status meaning the colors carried, such as red for decline.
6. **States.** Loading, empty and error states should use the same surfaces and spacing, not leftover gray boxes.

Don't change templates beyond what styling needs: wrapper classes are fine, but restructuring logic, renaming props or "improving" behavior is not. If you notice a real bug, mention it in your report rather than fixing it quietly mid-redesign.

## Step 5: Verify

1. Run the build (`npm run build` or the project's equivalent) and fix any errors.
2. Run the dev server and look at the app.
   - If a browser tool such as Playwright is available, visit **every route** at a desktop width (about 1440px) and a mobile width (about 390px). Take screenshots and actually look at them.
   - Check the console for new errors. Errors that existed before the redesign aren't yours, but mention them.
3. Check specifically:
   - Every nav item navigates, and exactly one is active.
   - The collapse toggle works and is remembered after a reload.
   - The mobile drawer opens and closes (Escape and backdrop) and focus returns.
   - Header items that moved (profile menu, language switch, filters) still work, and their dropdowns aren't clipped.
   - Text over glass is readable, especially table text, muted labels, and anything sitting over the bright parts of the background.
   - Nothing important is hidden behind the sticky toolbar.
   - Language switching still updates the sidebar labels, if the app has i18n.
4. If the project has tests, run them.

## Step 6: Report

Tell the user, briefly:
- what changed structurally: the sidebar, where each old header item went, and the new toolbar
- which files changed, and the new files (theme CSS and sidebar component)
- how to adjust the look: `--accent`, the background blobs, glass opacity and blur in `glass-theme.css`
- anything you didn't do or found: routes missing from the nav, pre-existing console errors, views that stay solid for readability, bugs you noticed but didn't touch
- screenshots or the URLs to look at
