# DESIGN.md — SWAPSPACE Design Directive

SWAPSPACE must look and feel like a credible, carefully designed campus-and-neighbourhood sharing product for students and neighbours in Mangaluru: practical on a phone, transparent about what is real versus test data, and polished enough to present to engineering faculty.

---

## 1. Strictly Avoid
- Gradients (especially as backgrounds), rainbow or unrelated accent colours, and purple-and-black "AI dashboard" styling.
- Neon colours, glowing orbs, decorative radial backgrounds, and sparkles.
- Emoji used as icons, or mixed icon styles and sizes.
- Repeated checkmark bullets and excessive em dashes in copy.
- Three identical feature cards repeated across pages, bento grids, identical rounded cards everywhere, and floating every element inside a card.
- Fake terminal windows or fake technical decoration.
- Glassmorphism, oversized corner radii, and drop shadows on everything.
- Coloured left borders as generic decoration (including on flash messages).
- Fake testimonials, invented user or item counts, fabricated ratings, invented "items borrowed" statistics, fake "people nearby" numbers, and stock photos of smiling people.
- Marketing hype (such as "Revolutionising sharing with next-gen innovation").
- Fake live indicators (no pulsing dots, moving map markers, animated counters, or "online now" badges).
- Excessive hover animation, bouncing, or animated arrows.
- Pricing tiers or subscription sections.
- Controls that look real but do nothing (no greyed-out placeholder buttons or dead links). Hide unbuilt controls until their milestone, or mark explicitly if ever needed.
- Huge empty hero sections, horizontal scrolling, and inconsistent spacing.

---

## 2. Visual Identity Tokens (Defined in `static/css/style.css`)

### Colours & WCAG AA Contrast (Minimum 4.5:1 for text)
- `--color-primary`: `#1F4E8C` (Primary ink blue — 7.75:1 on `#F6F7F9`, 8.31:1 on `#FFFFFF`)
- `--color-primary-dark`: `#153A66` (Dark primary hover/active — 11.48:1 with white text)
- `--color-bg`: `#F6F7F9` (Page background)
- `--color-surface`: `#FFFFFF` (Surface white — used selectively, not on every section)
- `--color-text`: `#1B2230` (Primary body text — 14.86:1 on `#F6F7F9`, 15.93:1 on `#FFFFFF`)
- `--color-text-muted`: `#5F6B7A` (Secondary text — 5.06:1 on `#F6F7F9`, 5.43:1 on `#FFFFFF`)
- `--color-border`: `#DCE1E8` (Hairline borders and dividers)
- `--color-accent`: `#3E7C8A` (Slate-teal accent used sparingly for borders/non-text highlights; 4.71:1 on `#FFFFFF`)
- `--color-accent-text`: `#356E7B` (Darkened slate-teal preserving the exact hue for text on `#F6F7F9` — 5.34:1 on `#F6F7F9`, 5.73:1 on `#FFFFFF`)

### Status Colours (Only for Real States)
- **Success:** text `#1E7A4F` on `#E6F3EC` (4.65:1)
- **Warning:** text `#8A5A00` on `#FFF3D6` (5.37:1)
- **Danger:** text `#B3261E` on `#FBE9E7` (5.58:1; white on `#B3261E` is 6.54:1)
- **Neutral:** text `#5F6B7A` on `#EEF1F4` (4.79:1)
- **Info:** text `#1F4E8C` on `#E8EEF6` (7.12:1)

### Typography
- Font stack: `"Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif` (no CDN fonts).
- Scale:
  - Base: `16px`
  - Small: `14px`
  - `h3`: `17px`
  - `h2`: `20px`
  - `h1`: `28px` on desktop, `24px` on mobile
- Weights: `400`, `600`, `700` only.
- Use `font-variant-numeric: tabular-nums` for rupee (`₹`) values, dates, distances, and counts.

### Spacing, Layout & Shape
- Spacing scale: `4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`.
- Content container: `max-width: 1120px` with consistent horizontal padding (`16px` mobile, `24px` desktop).
- Corner radius: `6px` for controls (buttons, inputs), `8px` for panels.
- Shadows: none by default; allow one soft shadow only for menus and dialogs.
- Control height: `44px` minimum height for buttons and single-line inputs everywhere.
- Distinct primary, secondary, and destructive button styles.

### Icons & Macros
- Copy only needed icons from Lucide (`lucide.dev`) as inline SVG inside `templates/_icons.html` via the `icon()` macro. Never invent or guess SVG path data; if an exact path is unavailable, use a text label instead.
- All icons are `20px`, `stroke-width="2"`, `aria-hidden="true"`, paired with a text label unless the meaning is unmistakable. Never load an icon library from a CDN.
- Shared UI patterns live in `templates/_macros.html`: `status_badge`, `form_field`, `flash_messages`, `item_tile`, `pagination`, `empty_state`.

---

## 3. Page-by-Page Design Guidelines
- **Home:** Editorial and concise. Headline `"Why buy when you can borrow?"`, one line of plain supporting text, real actions (`"Browse nearby items"` and `"List an item"` once those milestones are built), and a compact numbered `"How it works"` list (`1`, `2`, `3`) as plain text with numerals—never three identical cards. From Milestone 5, show real `"Recently listed"` items or an honest empty state.
- **Browse (Milestone 5):** Filter bar in one row on desktop and collapsible on mobile; 4:3 fixed image crop (`object-fit: cover`) with thin border and no shadow, or neutral `"No photo"` placeholder; working pagination; clear empty state.
- **Item Detail (Milestone 6):** Clear hierarchy of photos, title, price (`Free` or `₹... per day`), condition, area and `approx.` distance, owner with trust label, description, unavailable dates list, and request panel beside content on desktop (with jump button on mobile). Quiet secondary `"Report this item"` link.
- **Requests (Milestones 7–9):** Tables on desktop, stacked rows on mobile (no sideways scroll). Plain step progression (`Requested`, `Approved`, `Handed over`, `Returned`); `Rejected` and `Cancelled` as final states; `Overdue` clearly flagged. Confirmation before cancel or reject. Phone numbers revealed only after approval with an explanation.
- **Profile (Milestones 3 & 10):** Name, area, member since, trust label with visible inputs (completed exchanges, average rating, number of reviews) and link to `"How trust works"`. Show `"New member"` until 3 reviews. Never show email or phone publicly.
- **Forms:** Labels above inputs, helper text, inline errors beside fields, preserved values on error, submit button disabled after first click to prevent double submission. Photo upload clearly states limits (up to 4, jpg/png/webp, 3 MB each).
- **Maps (Milestones 3–4 only):** Leaflet picker for approximate area with OpenStreetMap attribution and note `"Shown as an approximate area, not an exact address"`.
- **Notifications (Milestone 7):** Plain list with text weight and small label for unread items (no pulsing dot), mark as read.
- **Admin (Milestone 11):** Dense tables and filters, status badges, audit log table, simple real numeric counts in one row (no decorative charts).
- **Errors (Milestone 6):** Plain `403`, `404`, `500` pages with explanation and link home; never expose stack traces.

---

## 4. Honest Content, Locale & Accessibility
- Never claim `"verified"`, `"insured"`, or `"guaranteed"`.
- Prefix all distances with `"approx."` (e.g. `approx. 1.4 km`).
- Keep `"Prototype - test data only"` banner on every page.
- Local Mangaluru realism: student/neighbour items and areas like Kottara Chowki, Kavoor, Kadri, Bejai, Lalbagh, Surathkal.
- Formatting: `₹` with Indian digit grouping, dates as `12 Dec 2026`, times in IST (`Asia/Kolkata`, stored as UTC).
- Copy tone: plain, direct, second person, zero hype.
- Accessibility: visible `2px` focus outline with `2px` offset on every interactive element; keyboard-usable mobile menu; `"Skip to content"` link; labels on all form fields; alt text on images; unique `<title>` per page; never use colour alone to show status; respect `prefers-reduced-motion`; transitions `120ms` to `150ms` on colour and outline only; responsive at `360px`, `768px`, and `1280px` with zero horizontal scrolling.
