# Development

How this repository is run. The design itself is in the [issues](https://github.com/mfalagan/mockbench/issues): issue n is milestone n.

## Builds, tags and versions

CI creates every tag and every release. Nobody pushes a tag by hand, and Claude Code cannot: its sessions are not allowed to push tags.

- **A push to a pull request builds the image.** CI tags that commit with the next `v0.(n-1).z` and publishes the build as a pre-release. The line `Closes #n` in the description tells it the milestone.
- **Merging publishes the milestone.** CI takes the build of the pull request's last commit, turns its pre-release into a release, and publishes the same image as `v0.n.0`, or `v1.0.0` for milestone 16. Nothing is rebuilt: only the manifest changes, to name the new version. If the last commit has no published build, this fails, so wait for the build, and test it, before merging.
- **The image does not know its version.** It holds only its build ID, the commit it was built from, which is what lets a tested build become a release unchanged. The version is in the manifest, so Imager shows it.

The work is done by `.github/workflows/release.yml` and `tools/release.sh`.

## Who can see the repository

- **Until the bench runner is attached (milestone 3), the repository is public.** Imager downloads the image from the release, the same way as for any user. Nothing in the repository supports flashing from a private one.
- **While the runner is attached, it is private.** From then on the runner does the flashing, so nobody needs to download anything.

Nothing private is ever written down, whichever applies: names, addresses, network layout, hostnames of other machines, or logs.

## Tests

Run everything with one command, which takes no arguments:

```bash
tests/run.sh
```

- **One entry point, one file for each milestone.** `tests/run.sh` calls every `tests/NN-*.sh`. The milestone files are there only for tidiness. Later milestones add files and never remove any.
- **One run does it all.** A test never asks to be run again. If something must happen twice, the test does it twice.
- **Manual steps are prompts.** Until milestone 3 a test may stop and ask for a step that needs hands, such as flashing a card. All such steps are functions in `tests/lib.sh`. When the runner arrives it replaces them, and from then on no test may ask for anything.
- **The computer needs four tools**: `ssh`, `curl`, `xz` and `mtools`. The last one breaks images on purpose, to check that a bad update is undone. The run downloads the build that is on the bench, so that build must be published.
- **The bench is `ssh mockbench`.** Tests know no address, hostname, user or key. They come from the SSH configuration that the [guide](guide/flashing-the-card.md) sets up.
- **The tests do not check which build they are testing.** They print its build ID. While testing is manual, whoever runs them makes sure that the card and the checkout come from the same commit.
- **The output can be shared.** It holds no names, addresses or keys.

## Pull requests

- One issue, one branch, one pull request.
- The guide is written first, then the milestone's test file, then the code.
- The "Design changes" section must be filled in, and CI checks it. Anything under "Frozen" in an issue changes only with mfalagan's approval, and the change is recorded in that issue.
