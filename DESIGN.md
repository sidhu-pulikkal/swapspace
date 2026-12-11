# DESIGN.md — SWAPSPACE Design Directive

SWAPSPACE must look and feel like a carefully designed, pure black-and-white campus-and-neighbourhood sharing storefront for students and neighbours in Mangaluru: crisp hierarchy on phones (`360px`–`390px`) and desktops (`1280px`), honest pricing (`Free` or `₹` per day, zero hidden fees or platform-held deposits), and polished enough for real-world use.

---

## 1. Strictly Avoid
- Colour accents outside black, white, and neutral greys (no blue, green, purple, red, or orange accents).
- Gradients used as flashy card backgrounds, neon colours, glowing orbs, or sparkles.
- Emoji used as icons, or mixed icon styles and sizes.
- Repeated checkmark bullets, bouncing arrows, fake testimonials, invented item or user counts, fabricated ratings, or scarcity claims.
- Controls that look real but do nothing (no placeholder buttons or dead links).
- Horizontal scrolling on mobile, cluttered cards, or hidden required fields.

---

## 2. Visual Identity Tokens (Defined in `static/css/style.css`)

### Monochrome Black & White Palette (WCAG AA Contrast >= 4.5:1)
- `--color-bg`: `#F5F5F5` (Outer presentation canvas — matches the monochrome Pendulum Hero)
- `--color-surface`: `#FFFFFF` (Crisp white panels, forms, and storefront cards)
- `--color-surface-subtle`: `#ECECEC` (Pale neutral photo frames and inset summary plates)
- `--color-primary`: `#0A0A0A` (Near-black ink for primary actions, active states, and headings)
- `--color-primary-dark`: `#262626` (Charcoal hover fill for dark pill buttons, white `#FFFFFF` text >= 14:1)
- `--color-text`: `#0A0A0A` (18.9:1 on `#F5F5F5`, 19.8:1 on `#FFFFFF`)
- `--color-text-muted`: `#525252` (Secondary text — 7.1:1 on `#F5F5F5`, 7.7:1 on `#FFFFFF`)
- `--color-border`: `#D8D8D8` (Hairline 1px separators and card rules)
- `--color-border-strong`: `#0A0A0A` (Active thumbnails, focused fields, and key rules)

### Monochrome State Tokens (Distinguished by Weight, Fill, Border & Label Text — Never Colour Alone)
- **Success / Confirmed (`Free`, `Returned`, `Active`, `Highly trusted`):** `#0A0A0A` text on `#FFFFFF` with `1.5px solid #0A0A0A` border
- **Info (`₹/day`, `Approved`, `Handed over`, `Trusted`):** `#0A0A0A` text on `#E8E8E8` with `1px solid #C8C8C8` border
- **Warning (`Paused`, `Building`):** `#171717` text on `#F2F2F2` with `1px dashed #525252` border
- **Alert / Inverted (`Overdue`, `Rejected`, `Removed`, `Suspended`):** `#FFFFFF` text on `#0A0A0A` solid inverted badge
- **Neutral (`Pending`, `Cancelled`, `New member`, `Guest`):** `#404040` text on `#EBEBEB` with `1px solid #D4D4D4` border

### Typography
- Body font stack: `"Inter", "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`
- Display accents (`h1` / hero / step numerals): `"Bricolage Grotesque", "Inter", system-ui, sans-serif`
- Scale: base `16px`, small `14px`, `h3` `17px`, `h2` `20px`–`22px`, `h1` `26px` on mobile / `32px` on desktop (hero uses fluid container scale).
- Use `font-variant-numeric: tabular-nums` for rupee (`₹`) values, dates, distances, and counts.

### Spacing, Layout & Shape
- Spacing scale: `4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`.
- Content container: `max-width: 1120px` with consistent side padding (`16px` mobile, `24px` desktop).
- Buttons: pill-shaped (`border-radius: 999px`), `44px` minimum height, crisp primary (`#0A0A0A`), secondary (`#FFFFFF` bordered), and destructive (`#171717` high-contrast).
- Inputs & panels: `8px` radius on controls (`min-height: 44px`), `10px` radius on bordered white panels, pale `#ECECEC` product photo plates.

### Icons & Macros
- Copy needed icons from Lucide (`lucide.dev`) as inline SVG inside `templates/_icons.html` (`20px`, `stroke-width="2"`, `aria-hidden="true"`).
- Shared UI patterns live in `templates/_macros.html`.

---

## 3. Storefront Page-by-Page Design Guidelines
- **Header & Footer (`base.html`):** Sticky white store bar (`#FFFFFF`, hairline bottom rule) with section links, `Guest` / signed-in account clarity, unread alert count, and a structured 3-column monochrome footer.
- **Home (`home.html`):** Seamless full-bleed monochrome Pendulum Wipe Hero followed by `"Why buy when you can borrow?"`, category quick-browse shelf pills, architectural 3-column `"How it works"` steps (`01`, `02`, `03`), and real `"Recently listed"` storefront tiles on pale neutral image frames.
- **Browse (`items/browse.html`):** Collapsible filter drawer on mobile, horizontal filter bar on desktop, square/cropped pale image tiles, pagination, clear empty states.
- **Item Detail & Borrow Checkout (`items/detail.html`):** Breadcrumb (`Browse / Category / Title`), left-rail photo thumbnails (`aria-pressed`) beside large `1:1` square product photograph on `#ECECEC`, clear pricing (`Free` or `₹/day`), area & `approx.` distance, trust label, unavailable dates, and persistent two-column Borrow Request checkout panel with grouped `<fieldset>` sections, live duration & estimated share summary right beside `"Send borrow request"`, and accessible error summary with first-invalid-field focus.
- **Requests, Profile, Forms, Maps, Notifications & Admin:** Clean monochrome panels, mobile-stacked tables (no sideways scrolling), inverted high-contrast `Overdue` / error states, and Leaflet map picker preserved cleanly without altering coordinates or logic.
