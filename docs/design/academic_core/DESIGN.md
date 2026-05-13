---
name: Academic Core
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#3f4852'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#6f7883'
  outline-variant: '#bec7d4'
  surface-tint: '#00629d'
  primary: '#00629d'
  on-primary: '#ffffff'
  primary-container: '#00a3ff'
  on-primary-container: '#00375a'
  inverse-primary: '#98cbff'
  secondary: '#40608b'
  on-secondary: '#ffffff'
  secondary-container: '#abcbfd'
  on-secondary-container: '#355581'
  tertiary: '#be0037'
  on-tertiary: '#ffffff'
  tertiary-container: '#ff6c7b'
  on-tertiary-container: '#6e001c'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#cfe5ff'
  primary-fixed-dim: '#98cbff'
  on-primary-fixed: '#001d33'
  on-primary-fixed-variant: '#004a77'
  secondary-fixed: '#d4e3ff'
  secondary-fixed-dim: '#a8c8fa'
  on-secondary-fixed: '#001c3a'
  on-secondary-fixed-variant: '#264872'
  tertiary-fixed: '#ffdada'
  tertiary-fixed-dim: '#ffb3b6'
  on-tertiary-fixed: '#40000c'
  on-tertiary-fixed-variant: '#920028'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.05em
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  sidebar_width: 260px
  header_height: 72px
  container_padding: 2rem
  gutter: 1.5rem
  stack_sm: 0.5rem
  stack_md: 1rem
  stack_lg: 1.5rem
---

## Brand & Style

This design system is built for clarity, institutional trust, and high operational efficiency. It follows a **Corporate / Modern** aesthetic, prioritizing information density and ease of navigation for academic environments.

The visual language is rooted in a "Clean Systematic" approach: utilizing generous white space to reduce cognitive load, precise grid alignment to convey organization, and a reliable color palette that feels authoritative yet modern. The experience is designed to feel dependable and official, stripping away unnecessary ornamentation in favor of functional clarity. High-contrast typography and a structured layout ensure that users can scan complex data—such as course schedules or financial records—with minimal effort.

## Colors

The palette is anchored by an energetic **Bright Blue** (#00A3FF) used for primary actions, branding, and status indicators. This is balanced by a **Dark Navy** (#002B54) which provides the necessary weight and authority for text, sidebar navigation, and headers.

- **Primary:** Bright Blue (#00A3FF) - Actionable elements, active states, and highlights.
- **Secondary:** Navy (#002B54) - Branding elements, headings, and high-level navigation.
- **Surface:** Pure White (#FFFFFF) - Main content cards and background layers to maximize legibility.
- **Background:** Soft Gray (#F8FAFC) - Page-level background to provide subtle contrast against white content cards.
- **Stroke/Dividers:** Light Gray (#E2E8F0) - Used for borders, horizontal rules, and grid lines.
- **Accent:** Crimson (#E11D48) - Reserved for critical alerts or secondary high-priority buttons.

## Typography

This design system uses **Inter** exclusively to achieve a utilitarian, neutral, and highly readable interface. The scale is designed to handle hierarchical data, using weight and size to differentiate between headers, metadata, and body content.

- **Headlines:** Use Bold (700) or Semi-Bold (600) weights in Navy (#002B54) to establish clear section breaks.
- **Body Content:** Standardized at 14px for density, using a medium gray (#64748B) for secondary information and Navy for primary information.
- **Metadata:** Use 12px Regular for secondary details (e.g., email addresses, room numbers) to maintain a clean visual hierarchy.
- **Active States:** Navigation links and active tabs should use Semi-Bold weights to denote focus.

## Layout & Spacing

The layout utilizes a **Fixed Sidebar / Fluid Content** model. The interface is divided into three distinct zones:
1.  **Sidebar:** A fixed-width column (260px) on the left for primary application navigation.
2.  **Top Header:** A horizontal bar (72px) containing search, global utilities, and the user profile.
3.  **Main Content Area:** A large fluid area that houses white "cards" which contain the actual page content.

On desktop, the main content uses a standard grid with 24px margins. Content within cards should follow a consistent vertical rhythm using 8px increments (0.5rem, 1rem, 1.5rem). For data-heavy lists, use condensed vertical padding to maximize information visibility.

## Elevation & Depth

This design system uses **Tonal Layers** rather than heavy shadows to create depth. The page background is a light off-white/gray, while the content "cards" are pure white. 

- **Primary Cards:** Use a very subtle, 1px border (#E2E8F0) and a low-opacity ambient shadow (0px 1px 3px rgba(0,0,0,0.05)) to separate them from the background.
- **Modals & Popovers:** Utilize a more pronounced shadow to indicate temporary overlay status.
- **Interactive Depth:** Buttons use flat color fills; avoid gradients or heavy skeuomorphism.
- **Lists:** Alternating row backgrounds (Zebra striping) use a subtle #F8FAFC fill to help the eye track horizontal data without the need for vertical dividers.

## Shapes

The shape language is **Soft** and restrained. Consistent corner radii are essential to maintaining the "organized and professional" personality.

- **Standard Elements:** Input fields, small buttons, and cards use a 0.25rem (4px) radius.
- **Large Cards:** Main content containers use a 0.5rem (8px) radius.
- **Pills:** Used exclusively for status badges or specific action tags to provide a visual contrast to the mostly rectangular grid.
- **Avatar:** User profile images should be perfectly circular to stand out from the rigid layout.

## Components

### Buttons
- **Primary:** Solid Bright Blue (#00A3FF) with White text. 4px border radius.
- **Secondary:** Solid Crimson (#E11D48) for high-alert or final actions.
- **Ghost/Outline:** Used for tertiary actions like "Print" or "Cancel," using a light gray border.

### Sidebar Navigation
- Icons should be simple, thin-line (2px stroke) in Navy.
- Active state: The background of the menu item becomes a very light blue, or the text/icon shifts to the primary Bright Blue.

### Data Lists & Tables
- **Rows:** Alternate colors (#FFFFFF and #F8FAFC).
- **Header:** Use Bold labels in Navy with a thin bottom border.
- **Grouping:** Use light gray pill-shaped containers for secondary info (e.g., "Group: 2 T1") within a list item.

### Tabs
- Horizontal tabs use a bottom-border indicator (2px height) in the Primary Bright Blue to show the active state. Inactive tabs are Medium Gray.

### Input Fields
- Search bar in the header should have a subtle background, a magnifying glass icon, and placeholder text in light gray.