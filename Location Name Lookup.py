import os
from pathlib import Path
import requests
import pandas as pd


def load_env_file(path):
    ''' Load KEY=value lines from a .env file into os.environ (existing variables win).'''
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


####### GLOBAL VARIABLES ##########

### API KEY FOR OpenCage Geocoding API (opencagedata.com)
### Read from the .env file next to this script (not tracked by git), or from
### an OPENCAGE_API_KEY environment variable. See .env.example for the format.
load_env_file(Path(__file__).parent / ".env")
api_key = os.environ.get("OPENCAGE_API_KEY")
if not api_key:
    raise RuntimeError("Add OPENCAGE_API_KEY=<your key> to the .env file (see .env.example)")
### Source File
source_file = "resorts.csv"
### Destination File
dest_file = "coordinate lookups.csv"
### Debug
debug = False

####### FUNCTIONS ##########

def get_location_name(latitude, longitude, api_key):
    ''' Function to query opencageapi to retirve information using Longitude and Latitude'''
    ''' https://opencagedata.com/api#reverse-resp '''

    url = "https://api.opencagedata.com/geocode/v1/json"
    params = {
        "q": f"{latitude},{longitude}",
        "key": api_key,
        "language": "en",
        "pretty": 1
    }


    ### Send request the the API
    response = requests.get(url, params=params)
    data = response.json()
    
    if debug == True:
        print("####################### DATA #############")
        print(data)

    ### Return the location name, logic to use different fileds where values don't exist.
    if data['results']:
        location_name = data['results'][0]['formatted']
        if '_normalized_city' in data['results'][0]['components']:
            location_name = data['results'][0]['components']['_normalized_city']
        elif 'county' in data['results'][0]['components']:
            location_name = data['results'][0]['components']['country']
        else:
            location_name = data['results'][0]['components']['state']
            
        if debug == True:
            print(location_name)

        return location_name
    else:
        return "Location not found."

### Function Test
if debug == True:
    # Example usage
    # Text Coordinates: 22.5722,14.3029

    latitude = 37.7749
    longitude = -122.4194
    location_name = get_location_name(latitude, longitude, api_key)
    
    print("#### Location Name ####")
    print(location_name)

### Read the source file into a dataframe:
df_resorts = pd.read_csv(source_file, encoding='latin1')

print("### 1/2 - Source File Loaded ###")

if debug == True:
    print(df_resorts.info())

### Intitiate strings for the output file:
### CSV Header
header_row = "ID, orig_resort, clean_resort, location, long, lat\n"
new_row = ""
file_content = "" 

### Add the header row to the file content
file_content = file_content + header_row

### Loop through each row
for index, row in df_resorts.iterrows():
    ### Call the function to get the location name from the API
    location_name = get_location_name(str(row['Latitude']), str(row['Longitude']), api_key)
    location_name = location_name.replace(",","|")

    ### Make the Row
    new_row = str(row['ID']) + "," + str(row['Resort']) + "," + location_name + "," + str(row['Latitude']) + "," + str(row['Longitude']) + "\n"

    if debug == True:
        print(new_row)
    ### Add to the file content
    file_content = file_content + new_row
    ### Clear the row
    new_row = ""

### Save the results to the destination file
with open(dest_file, "w", encoding="utf-8") as file:
    file.write(file_content)

print("### 2/2 - Output File Saved ###")