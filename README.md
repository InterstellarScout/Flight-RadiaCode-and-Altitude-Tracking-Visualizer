# Lazy Man's Altitude Tracker

**How does the radiation reading change as the plane climbs?** Drop in a flight track and a detector recording. The tracker matches them by UTC, keeps gaps visible, and builds an offline map, altitude plot, flight reports and a searchable recording library.

[Setup guide](docs/setup.md) · [Common Knowledge catalog](knowledge/flights.json) · [Agent instructions](AGENTS.md) · [Data format](docs/data.md) · [Contribute](CONTRIBUTING.md)

The starting collection covers six flights, 16,188 paired readings and 16,016 readings with supported aircraft positions. The 172 remaining measurements stay in the time series. The catalog is designed for people and AI agents to fork, check, and extend with flight-height observations.

![Example of the six routes between Boston, Chicago, Las Vegas and St. Louis](docs/routes.png)

## Run locally

Use Python 3.10 or newer. All builds use the standard library. No account, server, API key or external map tiles are required.

```sh
python3 build.py
```

Open `Flight Rad Logs/main.html` in a browser. On macOS, use `open "Flight Rad Logs/main.html"`. The browser-ready release ZIP can instead be extracted and opened directly.

* **Home** starts at the newest flight. Choose a flight by date and route, step backward or forward, and move along the chart to see the matching location.
* **Dashboard** shows every route and airport. Select a route or airport, pinch to zoom, drag to pan, or choose Fit route. The altitude scatter plot opens the selected flight when you click a point. Other views show time, latitude, altitude bands, flight phase, 3D track and cumulative dose when available.
* **Analysis** includes time coverage, missing telemetry and individual flight reports.
* **Knowledge** lists the flights, reported heights and sample counts by altitude. Download the 1,000 ft bands for analysis.
* **Recordings** shows detector series with linked positions, a measurement inspector, and CSV export. The shared collection uses aircraft positions. Time-series points without coordinates stay visible.

## Mark outliers and show averages

For automatic saving, run `python3 visualize.py` from the project root. Keep the terminal open while you work. The launcher opens a local browser tab, serves generated pages on 127.0.0.1 and saves your choices to `.local/outliers.json`. Press Ctrl+C to stop. Run `python3 build.py` again after adding recordings.

* Select a dot on Home, a dashboard reading chart or the recording viewer, then choose **Mark outlier**. The selected measurement disappears while **Hide marked outliers** is checked. Uncheck it to show the points again without clearing the marks. Select a marked point and choose **Unmark outlier** to remove its mark.
* Marks apply to one measurement channel. Hiding a dose-rate point leaves its count rate and temperature available. Charts rescale and recalculate their averages. Recorded values, flight summaries, integrated dose calculations and CSV downloads remain unchanged.
* Turn on **Average line** to display a trailing 60-second sample mean or select **Overall average** for a horizontal line. Time plots break the rolling line at recording gaps. Non-time scatter plots show the overall mean. Each visible sample carries equal weight.
* Directly opened HTML uses browser storage where available. Storage for local files may be separate per page. Choose **Outlier file → Download copy** or **Load file** to transfer your settings. Loading replaces your active marks. The private JSON file contains opaque sample IDs, measurement channels and the visibility setting. Git ignores the file and release ZIPs exclude it.

## Reading scales

Charts automatically fit the visible readings when you change flights, devices, sessions or measurements. Each axis includes a small margin so you can see changes even when a detector has a high baseline. All flights on the same plot share one scale. Compare the tick labels when switching charts. Scaling preserves every measured value and does not calibrate one detector against another.

## Temperature views

Use **Show temperature** at the bottom of Home to hide or show temperature throughout the visualizer. It starts on. Move the time slider to inspect temperature, altitude and radiation together. This display preference leaves the exported measurements intact.

In **Dashboard → Overview**, the temperature tracking table shows sample counts, minimums, medians and maximums. Select a flight in the table or choose **Graph category → Temperature** for temperature over time, altitude vs. temperature, and temperature vs. radiation. In the altitude comparison, select a point to isolate its flight. You can also select temperature as the measurement on a single route, heatmap, 3D path, latitude chart, altitude bands and ascent/descent chart.

The supplied WN819 and WN4431 tracks contain 9,133 in-window temperature samples. The other four flights have no temperature field. Values are raw. The sensor location and units are unverified, so these readings cannot establish cabin or outside air temperature.

## RadiaCode compatibility

Import JSON `.rctrk` exports from RadiaCode devices. The importer recognizes 101, 102, 103, 103G and 110 model labels, including common `RC-` variants. The included flights use a 103. Other labels were tested with synthetic metadata. Compatibility depends on the [export format](docs/setup.md#add-a-radiacode-flight). Live Bluetooth and USB acquisition are outside this workflow.

## How to add a recording

| File | Local destination |
| --- | --- |
| Aircraft CSV | `Flight Rad Logs/Raw/Flight Telemetry/` |
| RadiaCode JSON .rctrk | `Flight Rad Logs/Raw/RadiaCode/` |
| Utility-Tufty OpenLog journal such as F0000001.CSV | `Flight Rad Logs/Raw/Tufty/` |
| Other tracks for private viewing | `Recording Viewer/Raw/` |

Create the folders as needed and run `python3 build.py` again. An existing catalog flight already supplies the aircraft track. A new flight needs its own telemetry CSV. The [format guide](docs/data.md) covers overlap, device aliases, timing quality and unmatched rows.

Each contributed device dataset gets a unique random name, such as `unit-0a1b2c3d4e5f`. The visualizer displays it beside the model so two contributors with the same model remain distinguishable. [Generate and register a name](CONTRIBUTING.md#register-a-device) before submitting data.

The **Device** selector starts disabled. It unlocks after two distinct sources supply matched flight readings. The library filters by the sources actually present in the library. A device is a recording source, not necessarily a physically independent sensor. A Tufty paired to the same detector as a phone can observe the same event twice.

**All devices data** combines sample counts and the union of sampled time. Select an individual source for raw values or integrated dose. Combined charts use only channels with known conversion factors or units defined by the Tufty journal format. No conversion has been assumed for the supplied RadiaCode recordings. Unknown units stay blank. The detector is insensitive to parts of the cosmic field and cannot establish total aviation radiation exposure.

## How to contribute

1. **Prepare your change.** For a flight, check the [catalog](knowledge/flights.json) for duplicates and test your recording locally. Keep the originals in the ignored `Raw/` folders. Code, documentation and test improvements are welcome too.
2. **Fork or branch.** If you don’t have write access, fork the repository and create a branch in your fork. Collaborators can create a branch here.
3. **Review and test.** For flight data, register a unique device name and stage only the cleaned track, telemetry and catalog entries. Run the [verification checks](#how-to-verify) and rebuild.
4. **Open a pull request** against this repository’s `main` branch. Include your test results and address review feedback. A maintainer merges the change after the checks and review pass.

Follow the [contribution guide](CONTRIBUTING.md) for Git commands, the flight file checklist and how to sync after a merge.

## Privacy and provenance

The shared files retain actual flight dates, UTC times, routes, flight numbers, aircraft coordinates, model names, standardized filenames and in-window rates. These fields can reveal travel patterns. Do not submit personal itineraries, passengers’ personally identifiable information (PII), detector serial numbers, phone coordinates, addresses, original track titles, account details or out-of-window ground recordings. The input sources were Flightradar24 CSV and RadiaCode JSON exports. See [data notes](docs/data.md) before redistribution.

Local inputs, reports, exports and generated HTML are ignored by Git. HTML embeds the displayed data. Build anything intended for distribution from a clean checkout. Never upload your working directory wholesale.

## How to verify

```sh
python3 validate.py
python3 -m unittest discover -s tests
python3 -m unittest discover -s "Flight Rad Logs/Scripts"
```

## Disclaimer

This project was developed with agentic AI under the direction of an experienced human.

See [AGENTS.md](AGENTS.md) for the machine-readable catalog, extension points and test workflow. The [Folium boundaries](Flight%20Rad%20Logs/Scripts/Map-License.txt) are bundled under their original license.
