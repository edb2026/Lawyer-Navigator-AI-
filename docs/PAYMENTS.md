# Платные тарифы (скрыто, тестовый режим)

Страница тарифов: `/pricing/` (noindex, нет в меню и sitemap). Пока `pricing/config.js` содержит `api: ""`, оплата и вход выключены, а сайт работает как раньше: кнопки «Выбрать» только говорят, что оплата не подключена.

## Как устроено
- **Сервер:** `worker/` — Cloudflare Worker (бесплатно до 100 000 запросов в день) и база D1 (бесплатно 5 ГБ). Домен и почта уже на Cloudflare.
- **Вход без пароля:** человек вводит почту, получает код из 6 цифр (действует 10 минут, 5 попыток), вход держится 30 дней. Письма с кодом отправляет **Resend** (бесплатно 3 000 писем в месяц, 100 в день). MailerLite на бесплатном тарифе такие письма не отправляет.
- **Оплата:** Stripe Checkout (подписка) и страница Stripe для смены тарифа и отмены. Тариф сервер узнаёт у Stripe при входе и по вебхуку.
- **MailerLite:** платные попадают в группу своего тарифа («Тариф: Уровень 1/2/3»), отменившие — в «Тариф: Free». Бесплатный вход без подписки на рассылку никого в MailerLite не добавляет.
- **Разъяснение писем:** на сайте (не в приложении Claude) письмо идёт на сервер, сервер проверяет лимит (бесплатно 1 письмо в месяц, засчитывается только прочитанное письмо) и спрашивает Claude. Нужен ключ Claude API.

## Что нужно, чтобы включить (делает владелец)
1. **Stripe:** аккаунт (тестовый режим работает до подтверждения бизнеса). Создать 3 продукта с ценой «в месяц», вписать их `price_...` в `worker/wrangler.toml` (`PRICE_L1..3`). В Billing → Customer portal разрешить смену тарифа и отмену.
2. **Resend:** аккаунт, домен smartlawyernavigator.com (DNS-записи в Cloudflare), API-ключ.
3. **MailerLite:** API-ключ (Integrations → API).
4. **Claude API:** ключ для разъяснения писем. Модель в `LETTER_MODEL` (сейчас `claude-opus-5-6`, ей нужно хранение данных 30 дней; можно выбрать дешевле).
5. **Cloudflare:** `npx wrangler d1 create ln-pay`, id в `wrangler.toml`; `npx wrangler d1 execute ln-pay --remote --file=schema.sql`; секреты `wrangler secret put` для `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `RESEND_API_KEY`, `MAILERLITE_API_KEY`, `ANTHROPIC_API_KEY`, `CODE_PEPPER` (любая длинная случайная строка); `npx wrangler deploy`.
6. **Вебхук Stripe:** адрес `https://<worker>/api/stripe/webhook`, события `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`; его секрет `whsec_...` в `STRIPE_WEBHOOK_SECRET`.
7. Адрес Worker вписать в `pricing/config.js` (`api`). С этого момента вход и оплата работают на `/pricing/`. Для живых денег: ключи live вместо test и `test: false` в `config.js`.

## Проверка
`cd worker && npm install && npm test` — локально, Stripe, Resend, MailerLite и Claude заменены имитацией (`test/mock.mjs`): 31 проверка сервера и 24 проверки страницы.
