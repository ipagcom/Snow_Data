"""
Snowdata Loader Daily

Loads ECA&D (European Climate Assessment & Dataset) snow-depth files and writes
two clean CSVs for Power BI:

  * Snow_Data/snow_stations.csv    - station list (from Snow_Data/stations.txt)
  * Snow_Data/snow_records_all.csv - daily snow depth for every station,
                                     trimmed to the last YEARS_TO_KEEP years
                                     and limited to valid readings.

ECA&D text files start with a free-text description block, then a comma-
separated table whose header line begins with "STAID". Columns are padded
with spaces, so values need stripping after loading.
"""

from pathlib import Path
import shutil
import pandas as pd

#### Locations
# Folder this script lives in; all inputs/outputs are resolved relative to it
PROJECT_DIR = Path(__file__).parent
# Station metadata file (ID, name, country, lat/long, elevation)
STATIONS_FILE = PROJECT_DIR / "Snow_Data" / "stations.txt"
# Project folder holding one SD_SOUID<source id>.txt file per snow-depth source
# (the unzipped ECA&D ECA_nonblend_sd.zip download)
DATA_DIR = PROJECT_DIR / "ECA_nonblend_sd"
# Local copy of the SD_SOUID files inside the project; the script reads from here
SD_DIR = PROJECT_DIR / "SD_SOUID"
SD_DIR.mkdir(exist_ok=True)

#### Output folder (Snow_Data inside the project folder)
OUT_DIR = PROJECT_DIR / "Snow_Data"
OUT_DIR.mkdir(exist_ok=True)  # create it on first run; no error if it already exists

#### Keep this many years of data per station (counted back from each file's last date)
YEARS_TO_KEEP = 50


def find_header_row(path):
    """Return the index of the line that starts with 'STAID' (the column header)."""
    # The description block varies in length between files, so search for the
    # header instead of hard-coding the number of lines to skip.
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if line.lstrip().startswith("STAID"):
                return i
    raise ValueError(f"No STAID header found in {path}")


def read_eca(path, **kwargs):
    """Read an ECA&D text file into a DataFrame, skipping the description block."""
    # skiprows jumps straight to the header line; skipinitialspace drops the
    # padding after each comma. Extra kwargs (dtype, usecols, ...) pass through
    # to pd.read_csv.
    df = pd.read_csv(path, skiprows=find_header_row(path), skipinitialspace=True, **kwargs)
    # Header names can still carry trailing spaces, e.g. "STANAME   "
    df.columns = df.columns.str.strip()
    return df


# --- Stations ---
# Read everything as text so IDs and coordinates keep their original format,
# then strip the padding from every value in every column.
stations = read_eca(STATIONS_FILE, dtype=str).apply(lambda c: c.str.strip())
stations.to_csv(OUT_DIR / "snow_stations.csv", index=False, encoding="utf-8")
print("######### STATIONS #############")
print(stations.head())

# --- Copy SD_SOUID files from ECA_nonblend_sd into the project's SD_SOUID folder ---
# Skips files whose local copy already has the same size and timestamp, so
# re-runs only copy new or changed files. If ECA_nonblend_sd is empty, the
# script carries on with whatever is already in SD_SOUID.
copied = 0
for src in DATA_DIR.glob("SD_SOUID*.txt"):
    dest = SD_DIR / src.name
    src_stat = src.stat()
    if dest.exists():
        dest_stat = dest.stat()
        if dest_stat.st_size == src_stat.st_size and int(dest_stat.st_mtime) == int(src_stat.st_mtime):
            continue
    shutil.copy2(src, dest)  # copy2 keeps the modified time, used by the check above
    copied += 1
print(f"Copied {copied} new/changed SD_SOUID files to {SD_DIR}")

# --- Snow depth, all stations ---
# One file per source; sorted so the processing order (and output) is stable
files = sorted(SD_DIR.glob("SD_SOUID*.txt"))
if not files:
    raise FileNotFoundError(f"No SD_SOUID*.txt files in {SD_DIR} (or {DATA_DIR})")

frames = []  # one filtered DataFrame per file, combined after the loop
for n, path in enumerate(files, 1):
    # Columns: STAID = station ID, SOUID = source ID, DATE = YYYYMMDD,
    # SD = snow depth in cm, Q_SD = quality flag (0 = valid, 1 = suspect, 9 = missing)
    df = read_eca(path, usecols=["STAID", "SOUID", "DATE", "SD", "Q_SD"])
    # DATE is stored as an integer like 19800115; parse it into a real date
    df["DATE"] = pd.to_datetime(df["DATE"].astype(str), format="%Y%m%d")
    # Cutoff is relative to this file's latest date, not today, so stations
    # that stopped reporting years ago still keep a full window of history
    cutoff = df["DATE"].max() - pd.DateOffset(years=YEARS_TO_KEEP)
    df = df[(df["DATE"] > cutoff) & (df["Q_SD"] == 0)]  # last 50 years, valid readings only
    frames.append(df)
    print(f"[{n}/{len(files)}] {path.name}: {len(df)} valid rows")

# Stack all stations into one table with a fresh 0..n index
snow = pd.concat(frames, ignore_index=True)
# Text date columns for Power BI: YYYY/MM for monthly grouping, YYYY/MM/DD for daily
snow["year_month"] = snow["DATE"].dt.strftime("%Y/%m")
snow["formatted_date"] = snow["DATE"].dt.strftime("%Y/%m/%d")

print("######### COMBINED SNOW #############")
snow.info()
print(snow.head())

snow.to_csv(OUT_DIR / "snow_records_all.csv", index=False, encoding="utf-8")
print(f"Saved {len(snow)} rows to {OUT_DIR / 'snow_records_all.csv'}")
