# Super Enchants 3.1.4

Targets Endstone 0.11.15 / API 0.11 and BDS 1.26.60.6 (protocol 2225).

Uses a single optional-argument definition per command, fixes native typed-NBT fallback and enchantment removal, checks metadata writes, resolves numeric IDs from the live registry, includes `lunge`, and checks book inventory capacity. Failed operations report errors without replacing items with unenchanted fallbacks. The `opsec` access requirement remains enforced.

Validation: 25 automated tests and disposable Endstone/protocol-client checks cover all five command parsers and ten access-control checks. The reported syntax error on the user's 3.1.3 server remains unconfirmed: it was not reproduced, and no error logs were available. This release does not claim that incident is resolved. Retail inventory/anvil acceptance remains a deployment check.

Replace the previous wheel, keep one version installed, and fully restart Endstone.
