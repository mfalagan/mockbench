# mockbench

The design lives in the GitHub issues, not here. Issue n is milestone n. Read the whole issue before working on it, and the description of the `v1` GitHub milestone for the principles.

## Frozen design

- Never change anything under "Frozen" on your own. Stop, propose the change with a reason, and wait for mfalagan's approval. Then record it under "Design changes" in the issue.
- "To test" lists what is unknown. Measure it, record the result in the issue, and do what the table says.
- Every pull request lists its design changes or says "none".

## Working on a milestone

- One issue, one branch, one pull request. Milestone n builds are tagged `v0.(n-1).z`.
- Order of work: the guide, then the acceptance script, then the code.
- Merging closes the milestone and publishes the tested image files unchanged. Never rebuild for a release.
- This session cannot touch the hardware. Never report something as working on the board unless the bench runner or mfalagan has shown it.

## Writing

- No emojis anywhere: code, documents, commits, issues or pull requests.
- The guide is for users: plain words, and only what works today.
- The repository will become public. Never write down private details: names, addresses, network layout, hostnames of other machines, or logs.
