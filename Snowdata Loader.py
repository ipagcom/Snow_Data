
import pandas as pd
import os


#### Stations Data
stations_file = "Snow Data/stations.txt"
stations_start_line = 17

#### Snow Data
snow_file = "SD_SOUID/SD_SOUID101894.txt"
snow_start_line = 19 ## Lines to ignore at the beginning.
days_to_extract = 7952 # 20 Years


def load_textfile_to_df(file_name,start_line,days_to_extract):
    # Read the file starting from line 10 into a DataFrame
    with open(file_name, "r", encoding='utf-8') as file:
        lines = file.readlines()[start_line:]  # Skip the first 10 lines

    # Assuming the file has a CSV format
    df_csv = pd.DataFrame([line.strip().split(",") for line in lines])

    # Drop the second row (index 1, as indices are zero-based)
    df_csv = df_csv.drop(index=1)
    df_csv.columns = df_csv.iloc[0]  # Set the first row as the header
    df_csv = df_csv[1:]

    if days_to_extract != 0:
    # Check is the dataframe over days_to_extract rows and if it is use the last days_to_extract rows
        if len(df_csv) > days_to_extract:
            df_csv = df_csv.tail(days_to_extract)  # Get the last days_to_extract rows
    
    # Removing Leading Spaces
    #df_csv = df_csv.applymap(lambda x: x.lstrip() if isinstance(x, str) else x)
    df_csv = df_csv.apply(lambda col: col.map(lambda x: x.lstrip() if isinstance(x, str) else x))
    # Removing Trailing Spaces
    #df_csv = df_csv.applymap(lambda x: x.strip() if isinstance(x, str) else x)
    df_csv = df_csv.apply(lambda col: col.map(lambda x: x.strip() if isinstance(x, str) else x))

    return df_csv


stations_dataframe = load_textfile_to_df(stations_file,stations_start_line,0)

print('######### STATIONS #############')
print(stations_dataframe.head())

stations_dataframe.to_csv('snow_stations.csv', encoding='utf-8')

# Specify the directory
directory = "ECA_nonblend_sd"


snow_dataframe = load_textfile_to_df(snow_file,snow_start_line,0)
print('######### SNOW #############')
print(snow_dataframe.head())

snow_dataframe.to_csv('snow_records.csv', encoding='utf-8', index=False)

dataframes = []

# Loop through file names in the directory
'''
for filename in os.listdir(directory):
    filepath = os.path.join(directory, filename)  # Get the full path
    if os.path.isfile(filepath):  # Check if it's a file
        print(f"File: {filename}")
'''

 
for file in os.listdir(directory):
    if file.startswith("SD_SOUID188"):  # Check file name stem 
        print(file)
        filepath = os.path.join(directory, file)
        print(filepath)
        #df = pd.read_csv(filepath)  # Load the file into a DataFrame
        df = load_textfile_to_df(filepath, snow_start_line, days_to_extract)
        dataframes.append(df)      # Add it to the dataframe
        print(df.head())



# Combine all DataFrames
combined_snow_df = pd.concat(dataframes, ignore_index=True)
combined_snow_df.columns = combined_snow_df.columns.str.replace(' ', '')

print(combined_snow_df.info())

print("Combined DataFrame:")
print(combined_snow_df)

### Combine the dataframes together
combined_snow_df.to_csv('snow_records_all.csv', encoding='utf-8', index=False)

### Remove the Q_SD = 9 values
combined_snow_df = combined_snow_df[combined_snow_df['SD'] != -9999]
combined_snow_df = combined_snow_df[combined_snow_df['SD'] != '-9999']

# Convert DATE to string to extract year and month
# original_string[:4] + '/' + original_string[4:6] + '/' + original_string[6:]
combined_snow_df['DATE'] = combined_snow_df['DATE'].astype(str)
combined_snow_df['SD'] = combined_snow_df['SD'].astype(int)
#combined_snow_df['year_month'] = combined_snow_df['DATE'].str[:6]  # Extract YYYYMM
combined_snow_df['year_month'] = combined_snow_df['DATE'].str[:6].apply(lambda x: x[:4] + '/' + x[4:6])
combined_snow_df['formatted_date'] = combined_snow_df['DATE'].apply(lambda x: x[:4] + '/' + x[4:6] + '/' + x[6:])

print('###  Combined Snow DF ###')
print(combined_snow_df.head())


### Add the values in SD and combine by STATID, SOUID and Year Month
snow_by_month = combined_snow_df.groupby(['STAID', 'SOUID', 'year_month'])['SD'].sum().reset_index()

print(snow_by_month.info())
print(snow_by_month.head())

snow_by_month.to_csv('snow_records_monthly.csv', encoding='utf-8', index=False)