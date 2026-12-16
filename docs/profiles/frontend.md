# Профиль: фронт на TypeScript
React + Vite или Next.js (App Router), React Native + Expo для телефона; всё на TypeScript.
Общие правила (`docs/rules/`) действуют; здесь — как они ложатся на фронт.

## Правила
- **FE-1.** Файл — до 300 строк, функция и компонент — до 50 (ESLint `max-lines`, `max-lines-per-function`).
- **FE-2.** TypeScript `strict`, без `any` (`no-explicit-any`).
- **FE-3.** Имена: компонент — `ObjectType.tsx` (`BookingDialog.tsx`), модуль — `objectType.ts` (`dateFormat.ts`),
  хук — `useObject.ts`; файлы фреймворка — как требует он (`page.tsx`, `route.ts`). Коллекции и флаги — как NAME-2
  в camelCase: `playerList`, `isVisible`.
- **FE-4.** Любой текст — `t("ui.…")` (ESLint `i18next/no-literal-string`); ключ с русским текстом — в каталоге
  сервера (LANG-2).
- **FE-5.** Сеть — только слой канала: `fetch` и `WebSocket` — в адаптерах `src/channel/`, экран берёт готовый
  клиент (ESLint `no-restricted-globals`, `no-restricted-imports`, `no-restricted-syntax`).
- **FE-6.** Слои папок снизу вверх — `WEB_LAYER_LIST` в `eslint.config.js`; папка берёт только из нижних,
  соседей не знает; общее — в нижний слой.
- **FE-7.** Общая логика телефона и веба — в `shared/` без React Native и API браузера: хранилище и сеть приходят
  портами.
- **FE-8.** Токен — только в httpOnly-cookie; браузер ходит в API через свой прокси (`/api/backend/*`).
- **FE-9.** Цвета, отступы, шрифты — из темы; анимации — с `prefers-reduced-motion` (UI-8, UI-9).
- **FE-10.** Перед коммитом: `npm run lint`, `npm run typecheck`, `npm run build`; ядро `shared/` — Vitest; e2e —
  Playwright против стенда.
