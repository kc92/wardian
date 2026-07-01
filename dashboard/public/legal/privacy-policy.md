# Privacy Notice

Wardian is open-source, self-hosted software. There is no central Wardian
service that collects your data.

## Who controls the data

When you run Wardian, **you** (the operator) are responsible for any data it
stores — chat messages, moderation decisions, player identifiers, account
records, and logs all live in **your own** PostgreSQL and Redis instances, on
infrastructure you control. The maintainers of this project never receive that
data.

## Third-party processors you choose to enable

Wardian sends chat content to AI providers for analysis only if you configure
the relevant API keys:

- **Anthropic (Claude)** — for moderation analysis.
- **OpenAI** — for RAG embeddings, if enabled.

Review those providers' own data policies before sending production data, and
avoid sending personal data you are not permitted to share.

## Your responsibility as an operator

If you run Wardian as a service for others, you are the data controller. You are
responsible for providing your own privacy policy, honoring data-subject
requests, and complying with the laws that apply to you (e.g. GDPR, CCPA). The
software includes data-export and deletion endpoints to help you do this.

## License

This software is provided under the MIT License, "as is", without warranty. See
the [LICENSE](https://github.com/kc92/wardian/blob/main/LICENSE).
