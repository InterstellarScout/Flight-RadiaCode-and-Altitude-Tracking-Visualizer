# Set up Lazy Man's Altitude Tracker

## Open the six sample flights

1. Install Python 3.10 or newer. The project uses only the standard library. Download the [source ZIP](https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer/archive/refs/heads/main.zip) and extract it, or clone the repository as shown below.
2. Open a terminal in the folder containing `build.py`. If you downloaded the ZIP, skip the first two commands.
3. Check the Python version and build both viewers. On Windows, use `py -3` in place of `python3`.

```sh
git clone https://github.com/InterstellarScout/Flight-RadiaCode-and-Altitude-Tracking-Visualizer.git
cd Flight-RadiaCode-and-Altitude-Tracking-Visualizer
python3 --version
python3 build.py
```

Open `Flight Rad Logs/main.html` in your browser. On macOS you can run `open "Flight Rad Logs/main.html"`. Keep the generated folders together. After downloading the source, you can build and browse offline.

The initial build should report six flights and 16,188 paired readings. Open **Knowledge** to check the flight list and public device name. The device selector stays disabled until another source has matched readings. Use **Dashboard → Altitude vs. radiation → All flights** to compare flights.

## Add a RadiaCode flight

1. Export a track from the RadiaCode app in JSON `.rctrk` format. Keep your original backup. The flight importer expects a single detector and a `markers` array with numeric `date` (Unix seconds in UTC), `doseRate` and `countRate`. A spectrum or screenshot does not contain this time series.
2. Copy the file directly into `Flight Rad Logs/Raw/RadiaCode/`. Use a distinct filename for each new recording. A local filename matching a catalog track can override the bundled copy.
3. For a new flight, put the aircraft CSV in `Flight Rad Logs/Raw/Flight Telemetry/`. Name it with the departure date and flight number, for example `26.01.01-XX123.csv`. Follow the [CSV format](data.md#curated-input). For a flight already in the catalog, use its existing telemetry.
4. Run `python3 build.py` again and reload the browser. The build creates missing input folders and leaves existing files in place. Check `Flight Rad Logs/Processed/Recording-Inventory.csv` for the matching decision and number of readings used.

To view a track without aircraft data, copy it into `Recording Viewer/Raw/`, rebuild and open `Recording Viewer/Recording Viewer.html`. The viewer can also open a local JSON track directly. For a Tufty logger, follow the [journal guide](data.md#tufty-journals).

## Check the device and timing

The supplied recordings use RadiaCode-103. Model recognition also covers 101, 102, 103G and 110 in compatible exports. These labels do not guarantee that every app version uses the same schema or units. See the manufacturer's [100 Series specifications](https://radiacode.com/docs/en/100-series/device/tech-specs). Unknown local models display as RadiaCode.

If you have several local detectors of the same model, give each one a distinct private label. Create or merge these entries in `Flight Rad Logs/Raw/settings.json`, replacing the examples with actual filenames and route.

```json
{
  "device_labels": {"first.rctrk": "RadiaCode-103 A", "second.rctrk": "RadiaCode-103 B"},
  "routes": {"26.01.01-XX123": "BOS → ORD"}
}
```

- **No match:** Check the UTC ranges. Automatic pairing requires at least 20 overlapping RadiaCode markers and only one candidate flight. Review [manual assignment and clock settings](data.md#local-configuration-and-matching) before applying corrections.
- **Blank calibrated values:** Select one device to inspect raw readings. Only configure conversions when you can verify the units.
- **Missing positions:** The tracker retains readings across telemetry gaps. Check the aircraft track and timestamps before drawing conclusions.
- **Sharing:** Generated HTML embeds measurements. Keep local exports private. For public data, follow the [contribution guide](../CONTRIBUTING.md#register-a-device) to register a random device name and submit only reviewed fields.
