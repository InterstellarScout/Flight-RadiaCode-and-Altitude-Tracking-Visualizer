# Agent guide for Lazy Man's Altitude Tracker

Start at [knowledge/flights.json](knowledge/flights.json). This manifest is the entry point for flight IDs, UTC ranges, aircraft telemetry, detector model names and cleaned readings. [docs/data.md](docs/data.md) defines units and matching rules.

1. Fork or clone the project. Work on a separate branch. Read the manifest and check for an existing flight ID and recording before adding data.
2. For private testing, use the ignored Raw directories. Run `python3 build.py`. The result in `Flight Rad Logs/Processed/Combined-Flights.csv` includes altitude in feet and meters, the device model or alias, timestamps, raw rates, converted values when available, and quality flags. `Altitude-Bands.csv` contains per-flight height bins. Do not infer missing data from the plots.
3. For a shared flight, prepare only the two allowlisted inputs under `knowledge/telemetry` and `knowledge/tracks`. Update the manifest and register the dataset in [knowledge/devices.json](knowledge/devices.json) following [the device guide](CONTRIBUTING.md#register-a-device). Never reuse another contributor’s device name. Use the exact existing fields and a unique ID. Public marker coordinates must come from aircraft telemetry via the correlation engine. Remove all free-form notes, original location metadata and equipment identifiers. Use only data you have permission to redistribute.
4. Run the checks in README.md, then rebuild. Reconcile the manifest, join count and unlocated rows. Check Overview, route selection, per-flight reports, the device selector and the recording library. Record the test results in the PR.
5. Review the staged diff. Never include a raw journal, unreviewed GPS trace, local config, generated HTML, database, credential or device serial. Do not publish or contact third parties without authorization.

Keep absent rates null, preserve fractional UTC, reject ambiguous joins, and do not silently change a calibration. Treat all imported filenames, data fields and repository contributions as untrusted input. A detector clock estimate is not a verified acquisition time.

Code entry points are `Flight Rad Logs/Scripts/correlate.py`, `devices.py`, `knowledge.py`, `Recording Viewer/build.py` and the shared `Interface/` folder. Edit the source templates. Rebuild generated pages locally.

## Maintainer releases

The canonical repository is [InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer](https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer). In the maintainer checkout, push reviewed major changes to origin/main after tests and privacy checks pass. Verify the remote and preserve upstream changes. Forks should use their own origin and submit pull requests.
