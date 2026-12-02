# SupportIQ Visual System

## Direction
A calm, premium dark interface in warm copper and amber, with a friendly robot mascot holding a support ticket. Login and sign-up use a split layout with a glass card.

## Palette
| Role | Hex |
|---|---|
| Primary copper | `#B45309` |
| Gradient middle | `#92400E` |
| Deep brown | `#78350F` |
| Highlight amber | `#D97706` |
| Background | `#0C0907` |
| Panel | `#1B140F` |
| Text / muted | `#F7EEE4` / `#CDBBA8` |
| Success / error | `#4F8A63` / `#C2410C` |

## Typography
One family everywhere: **Sora** (weights 300-800).

## Components
- Buttons: copper gradient, white text, pill shape. Navigation buttons are ghost pills; the active page is tinted.
- Toasts: top-right, green (success), red (error), amber (info), auto-hide after ~5 s.
- Ticket cards: coloured left edge by status; ticket numbers are shown without `#`.
- Charts: compact donut and horizontal bars sharing the same status / priority / sentiment colours.
- Role-specific greeting for customer, agent and manager.

## Privacy rule
Sentiment is an internal signal. It is shown to agents and managers only, never to the customer.

## Colours by status
Pending `#D97706` - Open `#B45309` - In Progress `#CA8A04` - Resolved `#4F8A63` - Closed `#78716C`
