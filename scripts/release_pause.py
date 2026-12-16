#!/usr/bin/env python3
"""Select the repositories the Renovate run may touch: skip one while a release is being cut.

A repository is paused when
- a `release/*` pull request is open, or
- its open release milestone has reached the cut-off written in the milestone's description
  ("Cut-off YYYY-MM-DD") and the release's tag `RELEASE-<milestone title>` does not exist yet.

Usage: release_pause.py REPOSITORIES_IN REPOSITORIES_OUT [--summary FILE]
Reads one `owner/name` per line from REPOSITORIES_IN, writes the repositories that are not paused to
REPOSITORIES_OUT, and reports every skipped repository with its reason. Needs `gh` and a token in GH_TOKEN
(read access to pull requests, milestones and tags).
"""

import argparse
import dataclasses
import datetime
import json
import re
import subprocess
import sys

RELEASE_BRANCH_PREFIX = "release/"
TAG_PREFIX = "RELEASE-"
CUT_OFF = re.compile(r"cut-off\s+(\d{4}-\d{2}-\d{2})", re.IGNORECASE)


@dataclasses.dataclass(frozen=True)
class Decision:
    paused: bool
    reason: str


def decide(pull_requests, milestones, tag_exists, today):
    """Decide for one repository from its open pull requests and open milestones.

    `tag_exists(title)` tells whether the tag of the release named by a milestone title exists.
    """
    for pull_request in pull_requests:
        head_ref = pull_request["head"]["ref"]
        if head_ref.startswith(RELEASE_BRANCH_PREFIX):
            return Decision(True, f"release pull request #{pull_request['number']} ({head_ref}) is open")
    for milestone in milestones:
        cut_off = parse_cut_off(milestone.get("description"))
        if cut_off is not None and cut_off <= today and not tag_exists(milestone["title"]):
            return Decision(
                True,
                f"milestone {milestone['title']} reached its cut-off {cut_off.isoformat()} "
                f"and {TAG_PREFIX}{milestone['title']} is not tagged yet",
            )
    return Decision(False, "")


def parse_cut_off(description):
    if not description:
        return None
    match = CUT_OFF.search(description)
    if match is None:
        return None
    try:
        return datetime.date.fromisoformat(match.group(1))
    except ValueError:
        return None


def select(repositories, decisions):
    """Split the repositories into those to run on and the skipped ones with their reasons."""
    kept = [repository for repository in repositories if not decisions[repository].paused]
    skipped = {
        repository: decisions[repository].reason
        for repository in repositories
        if decisions[repository].paused
    }
    return kept, skipped


def gh_api(path):
    completed = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", path],
        check=True,
        capture_output=True,
        text=True,
    )
    pages = json.loads(completed.stdout)
    return [item for page in pages for item in page]


def tag_exists_in(repository):
    def exists(title):
        refs = gh_api(f"repos/{repository}/git/matching-refs/tags/{TAG_PREFIX}{title}")
        return any(ref["ref"] == f"refs/tags/{TAG_PREFIX}{title}" for ref in refs)

    return exists


def decide_for(repository, today):
    pull_requests = gh_api(f"repos/{repository}/pulls?state=open&per_page=100")
    milestones = gh_api(f"repos/{repository}/milestones?state=open&per_page=100")
    return decide(pull_requests, milestones, tag_exists_in(repository), today)


def read_repositories(path):
    with open(path, encoding="utf-8") as handle:
        return [line.strip() for line in handle if line.strip() and not line.lstrip().startswith("#")]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repositories_in")
    parser.add_argument("repositories_out")
    parser.add_argument("--summary", help="file the report is appended to")
    arguments = parser.parse_args(argv)

    today = datetime.datetime.now(datetime.timezone.utc).date()
    repositories = read_repositories(arguments.repositories_in)
    decisions = {repository: decide_for(repository, today) for repository in repositories}
    kept, skipped = select(repositories, decisions)

    with open(arguments.repositories_out, "w", encoding="utf-8") as handle:
        handle.write("".join(f"{repository}\n" for repository in kept))
    lines = [f"- checked {len(repositories)} repositories on {today.isoformat()} (UTC): {len(kept)} to run, {len(skipped)} paused"]
    lines += [f"  - paused {repository}: {reason}" for repository, reason in skipped.items()]
    print("\n".join(lines))
    if arguments.summary:
        with open(arguments.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
