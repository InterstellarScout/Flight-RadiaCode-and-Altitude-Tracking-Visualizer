# Contribute a flight

Fork this repository, create a branch, and follow [AGENTS.md](AGENTS.md). Software, documentation, parsing tests and flight-height observations are welcome.

For a new flight, provide the original altitude reference, sample timing, units, detector model and evidence that you may redistribute the selected fields. Keep numeric values as observed. Distinguish pressure altitude, aircraft-reported altitude and GPS altitude. Preserve known gaps and document the source of any correction.

Public contributions currently use one reviewed detector track per flight. Multiple local detectors for the same flight are supported through Raw folders. Submit a format proposal before changing the public schema.

Run the README checks before opening a pull request. Include a concise description of the change and review the files for personal metadata. Do not attach unfiltered logs to issues.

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
