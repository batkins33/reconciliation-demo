# Privacy / clean-room review

**Status: cleared for public use.**

This repository contains a data-reconciliation demo built for portfolio
purposes. Before publishing it anywhere, run this checklist again.

## Attestation

- The company name ("Example Facility Services"), all customer IDs,
  project IDs, work-order numbers, invoice/payment IDs, dates, dollar
  amounts, and every seeded exception in this dataset were **generated
  from scratch** by `fixtures/generate_fixtures.py` using a fixed random
  seed. Nothing was copied, renamed, rescaled, or "sanitized" from any
  real client, employer, or project dataset.
- The reconciliation logic (`src/normalize.py`, `src/reconcile.py`,
  `src/classify.py`) implements a general pattern (join two or more
  sources that should agree, surface what doesn't) that is not specific
  to any one client's schema, cost-code structure, or business rules.
- No file in this repository references any real company, project number,
  contract value, or individual by name.
- The placeholder company name deliberately uses the reserved-example
  convention (as RFC 2606 reserves `example.com` for documentation) so that
  it cannot plausibly collide with an operating business. **"Invented from
  scratch" is not by itself a safe test** — a name can feel fictional and
  still belong to a real company. This repository previously used a name
  that turned out to match an operating facility-services company with a
  BBB listing and an active EIN; the collision was accidental, but the
  attestation above was wrong for as long as it stood.

## Why this matters

The person building this demo currently holds a full-time role where the
strongest real evidence of this exact skill set exists inside a client
project marked business-sensitive. That evidence is genuinely strong, but
it cannot be used as public portfolio proof without the employer's
written permission (separate from this demo, and not yet obtained as of
this writing). This repository exists specifically so that a portfolio
case study doesn't have to wait on that permission.

## Before every future publish

- [ ] Re-read this file.
- [ ] Confirm no new fixture, script, or doc references real names, real
      dollar amounts, or a real project/job number.
- [ ] **Search the web for any company, product, or person name used as a
      placeholder before publishing.** Prefer `Example ...` style names.
      Do not rely on a name having been invented.
- [ ] If in doubt about a specific number or pattern, generalize it further
      rather than publishing it "to be safe."
