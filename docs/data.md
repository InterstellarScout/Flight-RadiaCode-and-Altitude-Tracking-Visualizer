# Common Knowledge data contract

## Curated input

Each entry in `knowledge/flights.json` refers to a CSV under `knowledge/telemetry/` and a JSON track under `knowledge/tracks/`. Use `YY.MM.DD-FLIGHT` for the local departure date and airline flight number. UTC dates can differ. For unambiguous route labels use three-letter IATA codes separated by “ → ”.

The [device registry](../knowledge/devices.json) assigns every catalog flight to exactly one public source. Each entry has only `device_name` (unique `unit-` plus 12 lowercase hexadecimal digits), `model` (equal to the manifest's `device`) and `flights` (a nonempty list of flight IDs). The combined CSV and device filters use `<model> <device_name>`. The model alone cannot distinguish independent contributors. The public name links observations across flights, so treat it as a pseudonym. See [registration](../CONTRIBUTING.md#register-a-device).

The CSV header is `Timestamp,UTC,Position,Altitude,Speed,Direction`. Timestamp is Unix seconds, UTC is ISO 8601 with Z, Position is a quoted latitude,longitude pair in decimal degrees, Altitude is reported feet, Speed is knots and Direction is degrees. Keep fixes strictly ordered. The public CSV omits the source callsign. Local FR24 exports can include other columns.

Public JSON is a minimal research subset of the .rctrk export. It is not a lossless device backup. Title equals the filename stem, devices contains one model name, and markers contain numeric date (Unix seconds), doseRate and countRate. Markers may also contain a finite numeric `temp`, including zero or negative values. Omit this key for missing samples. It is exported as `temperature_raw` without conversion or interpolation. The summary uses only paired samples and the altitude plot additionally requires a supported aircraft position. Sensor identity and units are unknown. Keep only markers inside the aircraft window. The catalog stores no phone coordinates. The viewer uses aircraft coordinates joined by time. The source export flag alone does not establish the dose scale.

The coordinate and time series are derived from user-supplied aircraft and detector exports. Public accessibility of a flight does not establish redistribution rights. Check source terms and permission before publishing data or derivatives. The bundled state polygons have their own MIT notice. The software and data have separate provenance.

## Tufty journals

Copy the unedited Utility-Tufty CSV to `Flight Rad Logs/Raw/Tufty/`. Both .csv and .CSV work. The expected header is:

```text
session,sequence,kind,elapsed_ms,source_ms,detector_tick_10ms,gps_utc,values,crc32
```

CRC32 is eight hex digits over the original bytes before the last comma. Only radiation_fix rows provide aligned measurements. Payload fields separated by pipes begin with reference sequence, timing quality, CPS, µSv/h, position quality, Unix UTC milliseconds, latitude, longitude and GPS altitude in meters. Remaining environment fields are ignored. A missing rate stays blank. The current adapter uses receipt_bound estimates with a valid UTC. It never derives dates from monotonic counters, GPS-only samples or manual review rows. Check `Processed/Tufty-Issues.csv` for missing time, checksum and duplicate conflicts. Journal marker_index is the physical line number. JSON marker_index is zero-based.

Identical session, sequence and millisecond records from the same source are de-duplicated. The flight timeline uses aircraft barometric altitude when available. The GPS measurement remains in device_altitude_m even when the aircraft altitude is absent. Diagnostic GPS disagreement is available only when device coordinates are present. The badge is a logger for a detector. Its model label is Tufty unless locally overridden. The adapter has been tested with synthetic checksummed records, not a physical capture.

## Local configuration and matching

Optional `Flight Rad Logs/Raw/settings.json` merges keys into the tracked defaults. Keep filenames unique. The following is a private example:

```json
{
  "device_labels": {"F0000001.CSV": "Tufty A"},
  "assign_tracks": {"F0000001.CSV": "26.05.13-UA283"},
  "clock_offsets": {"F0000001.CSV": 0}
}
```

Use neutral aliases for different units of the same model. Do not use serial numbers. Per-file dose_to_usvh and count_to_cps are positive multipliers, to be set only after independent confirmation. No settings file is needed for a normal badge log. Its rate fields follow the units defined by Utility-Tufty. This is not an independent calibration.

Catalog tracks pair by flight ID and overlap. Local aircraft and JSON files with the same name as a catalog entry take precedence. Local tracks require one unambiguous overlapping window with at least 20 markers, or one aligned Tufty fix. Manual assignments and exclusions are supported. UTC offsets are added before pairing. Never shift times solely to maximize overlap.

## Outputs

* Aircraft fixes are linearly interpolated up to 120 seconds, without extrapolation. Longitude and heading follow the shortest arc. Elapsed time includes taxi. Location gaps remain blank. A source with a calibrated dose channel uses trapezoidal integration up to 10 seconds between readings. Totals from independent devices are never added.
* Device filtering uses the source label. All devices data counts paired observations and takes the union of same-source sampling intervals up to 10 seconds. The raw CSV retains each source and both raw channels. Charts in combined mode omit unconverted values. Medians are observation-weighted. Coverage can include time without supported aircraft position.
* `Altitude-Bands.csv` uses half-open 1,000 ft intervals. Readings within the same device, flight, band and elapsed second are averaged first. Each available device-second then has equal weight. The n columns count device-seconds with usable units per channel. If no contributions have verified units, the means are blank. The HTML Knowledge view gives simpler 5,000 ft sample counts.
* Count and dose observations may be smoothed or repeated. Short flights, coverage gaps, detector response and geography affect comparisons. The results are exploratory and do not measure total aviation exposure.
