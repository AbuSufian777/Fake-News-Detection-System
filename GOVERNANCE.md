# Governance

This is a small, open project. This file says who can do what and how decisions
are made, so new contributors know how to grow into reviewers and maintainers.

## Roles

| Role | What they do | How to get it |
| --- | --- | --- |
| User | Runs the app, reports bugs, asks questions | No requirements |
| Contributor | Opens issues, shares datasets or benchmark items, sends pull requests | One merged, focused pull request or accepted data/docs contribution |
| Reviewer | Reviews pull requests in an area, labels issues, helps newcomers | A few merged pull requests in that area and helpful reviews |
| Maintainer | Merges pull requests, cuts releases, manages repository settings and security reports | Invited by an existing maintainer after sustained, reliable work |

The current maintainer is [@rdxhemadri](https://github.com/rdxhemadri). Area
ownership is listed in [`CONTRIBUTING.md`](CONTRIBUTING.md) and
[`.github/CODEOWNERS`](.github/CODEOWNERS).

## Decisions

- Small changes (docs, tests, bug fixes, datasets, new sources) use lazy
  consensus: one maintainer or reviewer approval is enough.
- Changes to a verdict stage, a model default, a safety rule or a licence need a
  maintainer review plus a test or a held-out evaluation that shows the effect.
- Never tune on `benchmark/heldout.jsonl` or the 50-item benchmark. Evaluation
  changes must say what data was used for fitting and what was held out.
- The free, keyless, local-first default stays. A paid or hosted service is
  always optional and bring-your-own-key.
- When a decision is unclear, open an issue and write the trade-off down. A
  maintainer makes the final call and says why.
- Security reports go through the private process in [`SECURITY.md`](SECURITY.md),
  not a public issue.

## Releases

- The project follows [semantic versioning](https://semver.org/).
- Maintainers update [`CHANGELOG.md`](CHANGELOG.md), bump the version in
  `pyproject.toml`, `fnd/__init__.py`, `CITATION.cff` and `extension/manifest.json`,
  push a `v*` tag, and let the Release and Docker publish workflows run.
- Each release names contributors who sent code, data, docs or reviews.

## Recognition and growth

- Every merged contribution is credited in the release notes and
  [`CHANGELOG.md`](CHANGELOG.md) where relevant.
- Good first issues are created from [`ROADMAP.md`](ROADMAP.md) and labelled
  `good first issue` and `help wanted`.
- Contributors who want more responsibility can ask a maintainer to review a
  pull request together or to be added as a reviewer for one area.
- There is no Contributor License Agreement. Contributions are accepted under
  the MIT License in [`LICENSE`](LICENSE).

## Amending this file

Open a pull request with the change and the reason. A maintainer reviews it like
any other project change.
