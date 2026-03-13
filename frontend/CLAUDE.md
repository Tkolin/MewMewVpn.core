# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Telegram Mini App for a VPN service (TklVPN). Built with Vue 3 + TypeScript, runs inside Telegram's WebApp container. All UI text is in Russian.

## Commands

- `npm run dev` — Start dev server (port 3000, all interfaces)
- `npm run build` — Type-check with vue-tsc then build with Vite
- `npm run preview` — Preview production build
- `npm run lint` — Run ESLint
- `npm run lint:fix` — Run ESLint with auto-fix

## Architecture (Feature-Sliced Design)

The project follows FSD layer conventions under `src/`:

- **app/** — Bootstrap, router, global styles. Entry: `main.ts`, routes in `router.ts` (5 routes: `/`, `/install`, `/install/steps`, `/topup`, `/referral`)
- **entities/** — Domain data models and API functions (`user/`, `payment/`, `referral/`)
- **features/** — Business logic as Vue composables (`useTopUp`, `useDevices`, `useReferral`, `useInstallSteps`)
- **pages/** — Route-level page components
- **widgets/** — Composite UI blocks combining multiple features (`StatusCard`, `ActionButtons`)
- **shared/** — Reusable code split into:
  - `api/` — HTTP client (ky) with Telegram auth header (`Authorization: tma {initData}`), base URL from `VITE_API_BASE_URL`
  - `config/` — Constants (prices, payment providers, install links)
  - `lib/` — Utilities: Telegram SDK wrappers (haptics, buttons, links), formatters (Russian locale/pluralization), clipboard
  - `ui/` — Base components: `AppButton`, `AppCard`, `AppSheet`, `AppBadge`, `AppSkeleton`, `AppIcon`, `AppDivider`

## Telegram SDK

The app uses `@telegram-apps/sdk-vue` (v2) which re-exports `@telegram-apps/sdk` (v3). All Telegram WebApp interactions go through the SDK — no direct `window.Telegram.WebApp` access.

- **Initialization**: `init()` is called in `main.ts` before Vue app creation
- **Wrapper layer**: `shared/lib/telegram.ts` wraps SDK functions with `.isAvailable()` guards and exports stable helpers (`hapticImpact`, `showBackButton`, `setMainButton`, `openLink`, `switchInlineQuery`, `getInitData`, etc.)
- **Clipboard**: `shared/lib/clipboard.ts` uses `copyTextToClipboard` from the SDK
- **Auth**: `shared/api/client.ts` uses `getInitData()` from `telegram.ts` for the `Authorization: tma {initData}` header
- **Types**: `SwitchInlineQueryChatType` imported from `@telegram-apps/bridge`

When adding new Telegram API interactions, always use SDK functions from `@telegram-apps/sdk-vue`, wrap them in `telegram.ts` with `.isAvailable()` guards, and import the wrapper in components.

## Key Patterns

- **Path alias**: `@` maps to `src/` (configured in both vite.config.ts and tsconfig.json)
- **State management**: Pinia store for user data (`useUserStore`); feature-local state lives in composables
- **API responses** follow `{ success: boolean, data: T }` / `{ success: false, error: string, code?: string }` shape
- **Telegram theming**: Tailwind config extends colors with `--tg-theme-*` CSS variables. Components use `tg-*` color utilities
- **Composables pattern**: Features expose hooks that encapsulate API calls + reactive state (e.g., `useTopUp()` handles amount selection, provider choice, payment creation)

## Styling

- Tailwind CSS 3 with custom theme in `tailwind.config.ts`
- Colors derived from Telegram theme CSS variables
- Mobile-first, scoped styles in SFCs
- Page transitions: slide + fade animations

## Environment

- `VITE_API_BASE_URL` — Backend API base URL (defaults to `/api`)
