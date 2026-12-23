# Repos that own their packaging

`pi-stomp` and `pistomp-recovery` keep `debian/` in their own repo. Merging a new `debian/changelog` version to `main` there releases it: to every pedal, or only to testers if it has a `~`. Any other merge becomes an unstable snapshot.

```
merge to main there → its CI passes → its Publish job → packages.yml here → apt
```

## Run it by hand

```bash
gh workflow run packages.yml -R TreeFallSound/pi-gen-pistomp --ref main
gh run list -R TreeFallSound/pi-gen-pistomp -w packages.yml -L 3
```

Or Actions → packages → Run workflow. You need write access here, not the token. **It publishes everything new, not one package**, and does not check the other repos' CI. The nightly run (07:23 UTC) does the same.

## The token

Each source repo's Publish job reads the secret `PI_GEN_PISTOMP_TOKEN`: one fine-grained token, stored in both.

1. GitHub → Settings → Developer settings → Fine-grained tokens → Generate:
   - Resource owner: `TreeFallSound`. An org owner may have to approve the token.
   - Repository: `pi-gen-pistomp` only.
   - Permission: Actions, read and write.
2. Store it. Each command prompts for the value:
   ```bash
   gh secret set PI_GEN_PISTOMP_TOKEN -R TreeFallSound/pi-stomp
   gh secret set PI_GEN_PISTOMP_TOKEN -R TreeFallSound/pistomp-recovery
   ```

The token belongs to whoever made it, and stops working when it expires or they lose access. Publish then fails, and the nightly run publishes instead. To replace it, repeat both steps.

## Moving another package to its own repo

1. **There:** make it a standard Debian source tree that builds with `dpkg-buildpackage` alone. Don't use `config.sh` variables: CI there lacks them, and changing one would not trigger a rebuild. Keep the changelog, so versions continue from the last release. One binary package must be named `<pkg>`.
2. **There:** copy the `package` and `publish` jobs from `pistomp-recovery`'s `.github/workflows/test.yml`, change the package name and `needs`, and set the secret.
3. **Here, after that merges:** replace everything in `debpkgs/<pkg>/` with one file, `source`:
   ```ini
   git = https://github.com/TreeFallSound/<pkg>.git
   branch = main
   ```
4. Check the PR's `plan`: it should say `snapshot`, not `release`.
