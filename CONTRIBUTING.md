# How to contribute

We welcome flight observations, bug fixes, documentation and tests. For a private recording, follow the [setup guide](docs/setup.md) and stop there. A fork, branch or pull request on GitHub can expose everything you push.

## 1. Prepare your change

Check the [flight catalog](knowledge/flights.json) for an existing flight ID and recording. Test new recordings in the local `Raw/` folders before preparing files for publication. For code or documentation, identify the change and how you will verify it. AI agents should also read [AGENTS.md](AGENTS.md).

## 2. Fork or create a branch

Choose one path. If you already have a clone, run `git remote -v` to confirm where you will push and skip the clone step.

**Without write access**, [fork the repository](https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer/fork) on GitHub. Replace `YOUR-USERNAME` with your GitHub username in the clone URL.

```sh
git clone https://github.com/YOUR-USERNAME/Flight-RadiaCode-and-Altitude-Tracking-Visualizer.git
cd Flight-RadiaCode-and-Altitude-Tracking-Visualizer
git remote add upstream https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer.git
git fetch upstream
git switch -c contribute/my-change upstream/main
```

**With write access**, create a branch in the shared repository.

```sh
git clone https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer.git
cd Flight-RadiaCode-and-Altitude-Tracking-Visualizer
git fetch origin
git switch -c contribute/my-change origin/main
```

Use a descriptive branch name in place of `contribute/my-change`. The push command below uses your current branch.

## 3. Make the change

For software or documentation, edit the source files, add tests where relevant and [skip to verification](#4-verify-and-review). For a flight, follow the [data format](docs/data.md) and prepare these four files. Use the same flight ID throughout. The example `26.01.01-XX123` represents a local departure date and flight number.

| File | What to include |
| --- | --- |
| `knowledge/telemetry/26.01.01-XX123.csv` | Ordered aircraft fixes with UTC, aircraft coordinates, altitude, speed and direction |
| `knowledge/tracks/26.01.01-XX123.rctrk` | Flight ID as title, one detector model and only in-window markers with `date`, `doseRate` and `countRate`. Include numeric `temp` only when recorded. |
| [knowledge/flights.json](knowledge/flights.json) | A new entry with the route, flight number, filenames, model, marker count and first and last telemetry times |
| [knowledge/devices.json](knowledge/devices.json) | The flight ID under the correct [registered device](#register-a-device) |

Remove passenger information, phone coordinates, device serials, account details, free-form notes and ground recordings. Dates and aircraft routes can still reveal travel patterns. Share only data you have permission to redistribute.

For a new flight, provide the original altitude reference, sample timing, units, detector model and evidence that you may redistribute the selected fields. Keep numeric values as observed. Distinguish pressure altitude, aircraft-reported altitude and GPS altitude. Preserve known gaps and document the source of any correction.

Public contributions currently use one reviewed detector track per flight. Multiple local detectors for the same flight are supported through Raw folders. Submit a format proposal before changing the public schema.

## Register a device

For each new contributor and detector combination, run this command from the repository root.

```sh
python3 validate.py --new-device-name
```

Copy the printed name into a new entry in [knowledge/devices.json](knowledge/devices.json). The command only prints a name. Replace both example values below with your generated name and actual catalog flight ID. Keep the exact model from your track and manifest.

```json
{
  "device_name": "unit-0a1b2c3d4e5f",
  "model": "RadiaCode-103G",
  "flights": ["26.01.01-XX123"]
}
```

Use the same entry for later flights from that source. Add a separate entry for another detector or contributor, even for the same model. Never use a username, serial number, or a hash of either. A shared name links the listed flights publicly. If you cannot identify the original source reliably, create a fresh entry.

Run `python3 validate.py` and `python3 build.py`. Validation rejects duplicate names, missing or repeated flight assignments, conflicting models and extra fields. Inspect **Knowledge → Flight catalog** for the expected label. Reviewers should confirm that new contributors have created their own entries. The validator cannot establish device ownership.

## 4. Verify and review

Run these commands from the repository root with Python 3.10 or newer.

```sh
python3 validate.py
python3 -m unittest discover -s tests
python3 -m unittest discover -s "Flight Rad Logs/Scripts"
python3 build.py
git status --short
```

Open `Flight Rad Logs/main.html`. For a flight, check the date, route, device label, reading count and any gaps against your inputs. A local recording can override a catalog file with the same name, so verify the public version in a clean checkout too.

Stage only the intended files. For a flight, replace the example ID in both paths. For other changes, use `git add` with the specific files you edited instead.

```sh
git add knowledge/telemetry/26.01.01-XX123.csv knowledge/tracks/26.01.01-XX123.rctrk
git add knowledge/flights.json knowledge/devices.json
git diff --cached --check
git diff --cached
```

Review the staged content for private information. Never force-add ignored inputs, generated HTML or reports. If you staged the wrong file, run `git restore --staged -- "path/to/file"` to keep it on disk and remove it from the proposed commit.

## 5. Push and open a pull request

Use a commit message that describes your change.

```sh
git commit -m "Add reviewed flight observations for XX123"
git push -u origin HEAD
```

On GitHub, choose **Compare & pull request**. Set the base to **InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer → main** and the head to your branch. For a fork, choose **compare across forks** if needed. Check **Files changed**, complete the pull request checklist and include the commands you ran and their results. Do not attach raw logs.

## 6. Review, merge and sync

Address feedback by committing to the same branch and running `git push`. The pull request updates automatically. A maintainer reviews the diff, confirms the privacy and device checks for data contributions, waits for GitHub Actions to pass and selects **Merge pull request → Confirm merge**.

After GitHub shows **Merged**, update your local checkout. In a shared clone, run `git switch main` followed by `git pull --ff-only origin main`. For a fork, use the following commands.

```sh
git switch main
git fetch upstream
git merge --ff-only upstream/main
git push origin main
```

If a fast-forward fails, inspect the divergent commits before continuing. Keep your branch until you have verified the merged change on `main`.
