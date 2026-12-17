# Project name selection: evaluation criteria

The working name from the original spec was `rusthook`. Once the project became
multi-language (Rust, Go, Python, Node.js), that folder name was no longer accurate.
Below: a short panel of three roles and the final decision.

## Role criteria

| Role | Criteria |
|---|---|
| Presentation | Pronounceable and memorable (English), appropriate for a CV/portfolio, no obvious collisions with major brands, descriptive meaning without being loud |
| Engineering | One word, lowercase, no hyphens or abbreviations; folder name = repository name = binary name; language-neutral; short in the terminal and in CI paths |
| Product & risks | Trademark risks: handle/domain availability, trademark search, cost of a naming mistake (collisions must be checked before public announcement) |
| Management | Clear monorepo folder structure (`<project>/<lang>`), predictable artifact names, a newcomer understands the layout in 10 seconds |

## Candidates

| Name | Presentation | Engineering | Management |
|---|---|---|---|
| **hookrelay** | + two clear parts (hook + relay), easy to say and spell out | + one word, binary/package/repo all match, language-neutral | + `hookrelay/{rust,go,python,node}` reads unambiguously |
| webhookforge | + "forge" sounds craftsman-like | − longer; forge-semantics is about building, not delivery | ± ok, but longer in paths |
| hookline | + wordplay (tagline) | − "hotline" connotation, misleading in search | − newcomer doesn't see "delivery" in the name |
| posthook | ± simple | − high collision risk (PostHog/Postmark family) | ± |
| relayhook | ± descriptive | − reversed word order sounds awkward | ± |
| hooksmith | + craftsman character | − "smith" implies forging, not relaying | ± |

## Panel votes

- **Presentation:** hookrelay is pronounceable on first read and explains the product in seconds: a webhook relay.
- **Engineering:** one word, lowercase, identical for folder, binary and package; language-independent. `rusthook` is kept only as the crate name inside `rust/` — for historical reasons.
- **Management:** `hookrelay/{rust,go,python,node,java,php}` needs no explanation at onboarding: folder = language, each contains its own git repository with its own SDLC history.
- **Product & risks:** name collisions are verified before public announcement; if the handle is taken, a `-service` suffix is added, folder structure unchanged.

## Decision

**Project: `hookrelay`** (folder `hookrelay/`, contents: `rust/`, `go/`, `python/`, `node/`, `java/`, `php/`).

Note: trademark search was not performed; a search for `hookrelay` on GitHub and npm is recommended before any public announcement, and a suffix (`hookrelay-service`) added if needed.
