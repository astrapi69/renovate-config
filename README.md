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

- **Ecosystems:** the `gradle` manager (build files and the version catalog), `gradle-wrapper` and `github-actions`.
  GitHub Actions are pinned to the full commit SHA with the version as a comment
  (`helpers:pinGitHubActionDigestsToSemver`).
- **No cooldown:** `minimumReleaseAge` is not set, so an update is proposed as soon as it is released.
- **Held back:** `gradle/actions` stays below v6, for licence reasons. The reason is written in the rule itself.
- **Groups:** one pull request per ecosystem (`gradle dependencies`, `gradle wrapper`, `github actions`).
- **Schedule:** Mondays between 00:00 and 08:59 UTC; the dependency dashboard is on.
- **Pull requests:** titled `build(deps): ...`, no automerge, no emoji and no promotional footer in their text.

## The run

`.github/workflows/renovate.yml` runs [renovatebot/github-action](https://github.com/renovatebot/github-action) every
Monday at 03:17 UTC and by `workflow_dispatch`. The repositories it runs on are listed in `repositories.txt`; a manual
run can name others. Inputs of a manual run:

- `dry-run` (default true): Renovate's `dryRun: full`, which logs what it would do and changes nothing.
- `repositories`: comma separated `owner/name`, instead of the list.
- `ignore-schedule`: ignore the preset's schedule, so that a run outside its window proposes updates.
- `preset-without-repo-config`: apply the preset to a repository that has no `renovate.json` yet.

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
