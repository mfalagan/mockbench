# mockbench

The design lives in the GitHub issues, not here. How the repository is run is in [docs/development.md](docs/development.md): read it too. Issue n is milestone n. Read the whole issue before working on it, and the description of the `v1` GitHub milestone for the principles.

## Frozen design

- Never change anything under "Frozen" on your own. Stop, propose the change with a reason, and wait for mfalagan's approval. Then record it under "Design changes" in the issue.
- "To test" lists what is unknown. Measure it, record the result in the issue, and do what the table says.
- Every pull request lists its design changes or says "none".

## Working on a milestone

- One issue, one branch, one pull request. Its description has a line `Closes #n`, which CI uses to choose version numbers.
- Never create, move or delete a tag or a release. Claude Code sessions cannot push tags (Anthropic enforces this), so CI does it all. To publish a build, push to the pull request's branch.
- Order of work: the guide, then the milestone's test file, then the code.
- `tests/run.sh` is the only test entry point. Follow the rules for tests in docs/development.md.
- Merging closes the milestone and publishes the tested image files unchanged. Never rebuild for a release.
- This session cannot touch the hardware. Never report something as working on the board unless the bench runner or mfalagan has shown it.

## Writing

- No emojis anywhere: code, documents, commits, issues or pull requests.
- The guide is for users: plain words, and only what works today.
- The repository is public until the bench runner is attached, and will be again for `v1.0.0`. Never write down private details: names, addresses, network layout, hostnames of other machines, or logs.
