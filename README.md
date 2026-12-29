# renovate-config

The shared [Renovate](https://docs.renovatebot.com) preset of the astrapi69 repositories, and the workflow that runs
self-hosted Renovate on a schedule. The repository holds nothing else, so that the schedule and its token touch no
other repository.

## The preset

`default.json` is what a repository extends with a `renovate.json` of one line:

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["github>astrapi69/renovate-config"]
}
```

What it sets:

- **Ecosystem:** the `github-actions` manager only. The Gradle wrapper and the version catalog are raised once per
  cycle by the repository's make targets (`gradle-update`, `version-catalog-update`), which also write the checksums
  and the dependency metadata a Renovate pull request could not. GitHub Actions are pinned to the full commit SHA with the version as a comment
  (`helpers:pinGitHubActionDigestsToSemver`).
- **No cooldown:** `minimumReleaseAge` is not set, so an update is proposed as soon as it is released.
- **Held back:** `gradle/actions` stays below v6, for licence reasons. The reason is written in the rule itself.
- **Groups:** one pull request for the actions (`github actions`).
- **Schedule:** Mondays, the whole day in UTC, since GitHub can start a scheduled run hours late: planned for 03:17,
  the first two started at 10:45 (2026-12-21) and 11:43 (2026-12-28). `tests/test_schedule_window.py` holds the window
  and the workflow's cron line together. The dependency dashboard is on.
- **Pull requests:** opened as drafts, titled `build(deps): ...`, no automerge, no emoji and no promotional footer in their text.

## The run

`.github/workflows/renovate.yml` runs [renovatebot/github-action](https://github.com/renovatebot/github-action) every
Monday at 03:17 UTC and by `workflow_dispatch`. The repositories it runs on are listed in `repositories.txt`; a manual
run can name others. Inputs of a manual run:

- `dry-run` (default true): Renovate's `dryRun: full`, which logs what it would do and changes nothing.
- `repositories`: comma separated `owner/name`, instead of the list.
- `ignore-schedule`: ignore the preset's schedule, so that a run outside its window proposes updates.
- `preset-without-repo-config`: apply the preset to a repository that has no `renovate.json` yet.
- `preset`: the preset `preset-without-repo-config` applies, by default this one; `github>astrapi69/renovate-config#<commit>`
  tries a change of the preset before it is merged.
- `ignore-pause`: run on a repository although a release is being cut there (next section).

### The pause during a release

Before Renovate starts, `scripts/release_pause.py` drops every repository in which a release is being cut, so that no
dependency update lands between the cut-off and the tag. A repository is paused while

- a pull request from a `release/*` branch is open, or
- an open milestone has reached the cut-off written in its description (`Cut-off YYYY-MM-DD`, any letter case) and the
  tag `RELEASE-<milestone title>` does not exist yet.

The decision is a function of the open pull requests, the open milestones, the tags and today's date (UTC), and
`tests/test_release_pause.py` covers both cases and their edges (the day of the cut-off, a cut-off ahead, a tag that
ends the pause, a milestone without a cut-off). The tests run in `validate.yml` on every push and pull request. Each
skipped repository and its reason appear in the job summary of the run.

The run uses the secret `RENOVATE_TOKEN` when it is set, else the workflow's own `GITHUB_TOKEN`. Without the secret
the scheduled run is a dry run and can only read. A run that opens pull requests needs that token; the maintainer
alone makes and sets it. The `github-actions` manager needs a token with the `workflow` scope to change workflow files
([the action's README](https://github.com/renovatebot/github-action#special-token-requirements-when-using-the-github-actions-manager)).

The Renovate version (`45.39.0`) is pinned in two places, the workflow and `validate.yml`; they change together.

## Validation

`.github/workflows/validate.yml` runs `renovate-config-validator --strict` on `default.json` on every push and pull
request.

## License

[MIT](LICENSE)
