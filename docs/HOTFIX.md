# Hotfixes

How to ship one fix without releasing everything else on main. For pi-stomp and pistomp-recovery, which own their Debian packaging.

1. **Fix main first**, with a normal PR.
2. **Create a release branch from the commit pedals are running.** It is the upstream sha in the inputs.json of the package's latest stable release, on this repo's Releases page. To fix testers only, start from their pre-release and see below.
3. **Open a PR into the release branch.** Cherry-pick the fix. Then, as the last commit, add a version. The text in quotes is the changelog note players will read:
   ```bash
   uv run --no-project tools/release.py revision "Fixed the tuner freezing."
   ```
   This raises the number after the dash: 3.4.2-0 becomes 3.4.2-1. The note is one plain-text bullet; Markdown is not stripped.

   In pi-stomp the cherry-pick conflicts in `CHANGELOG.md`, and the incoming side is all of main's `[Unreleased]`. Keep the release branch's file (`git checkout HEAD -- CHANGELOG.md`, then `git cherry-pick --continue`). Leave the bullet on main: the next release lists the fix again.

   After merging a pi-stomp release, tag the branch tip and push the tag: `git tag hotfix/3.4.2-1 origin/<release branch>`. `util/expand-git.sh` on a pedal fetches only main and tags, so without it the script fails. Do not use a `v*` name.
4. **Publish it.** In this repo, open a PR that changes the branch in `debpkgs/<pkg>/source` from main to the release branch. The plan check must list your version as a release. Merge, and wait for the packages workflow to finish.
5. **Revert that PR.** Until you do, nothing new on the package's main is published.
6. **Copy the changelog entry back to main.** In the package's repo, on a new branch from main, run `release.py port origin/<release branch>` and open a PR. Never do this before step 4 has published: everything on main could ship as the hotfix.
7. **Cut a new pre-release from main right away**, after a stable hotfix. Only that gives testers both the fix and the features they were testing.

## Testers only

Skip step 7, and in step 3 add a pre-release instead:

- **pistomp-recovery:** `revision --pre`, with a note as above.
- **pi-stomp:** `cut --pre` with the version being tested, such as 3.4.3. Its notes come from CHANGELOG.md. After merging, run `release.py tag` on the release branch and push the tag.
