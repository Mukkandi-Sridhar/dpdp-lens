# Contributing

Issues and pull requests are welcome.

- **Legal corrections:** name the section of the Act or the rule, and link the official text. The checklist is
  `src/dpdp_lens/checklists/dpdp.yaml`; no code change is needed.
- **Wrong verdicts:** give the policy URL, the requirement ID (for example `N6`) and the sentence that shows the mistake.
- **Code:** run `.venv/bin/pytest` before opening a pull request and add a test for any change in behaviour.
- **Never commit** API keys, saved policy texts or `.env`.

The method for the current study is frozen (`data/frozen_method.txt`). Changes to the checklist, prompts or checks go into a
later version, so that the published numbers stay reproducible.
