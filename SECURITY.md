# Security

Please do not put the details of a security problem in a public issue. Open an issue that says only that you found one, and
the maintainer will arrange a private way to talk.

Good to know:

- The web page listens only on `127.0.0.1` and refuses requests sent by other websites. It has no login, so do not put it
  on a public server.
- API keys are read from `.env`, which Git ignores. If you publish a key by mistake, delete it at your provider at once.
- An AI audit sends parts of the policy to your API provider. The quick check sends nothing to an AI service.
