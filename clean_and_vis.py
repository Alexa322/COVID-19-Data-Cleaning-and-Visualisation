import shutil
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


#1. READ
shutil.copy('../python project/compact.csv', 'compact_backup.csv') #create a backup
df = pd.read_csv("../python project/compact.csv") #import csv file
# #prints all columns which have at least one null value
# df.isnull().any()
# # 61 columns and 491818 rows
# print(df[df["total_cases"].isna() == True]) #what rows have NaN valyes

#2. RENAME
# rename columns in .csv if current naming convetion is not appropriate
# in this case all names are fine
# df = df.rename(columns={}) 


#3. NAN VALUES
#check what columns have NaN values and how many
columns_to_remove = []
# count = 0
for column in df.columns:
    if df[column].isna().any():
        percent = df[column].isna().sum()/len(df) * 100
        if (percent>50):
            columns_to_remove.append(column)
            # count+=1
#many columns had NaN values more than 50% of the time, drop them, in this case we have 37 bad columns
#3.1 DROP COLUMNS
# print("Removing columns : {}".format(columns_to_remove)) #see which onces to remove

# print(count)


df.drop(columns=columns_to_remove, inplace=True)

#check is they were removed
# for column in df.columns:
#     if df[column].isna().any():
#         percent = df[column].isna().sum()/len(df) * 100
#         if (percent>50):
#             print("{} : {}".format(column, percent))

# for column in df.columns:
#     if df[column].isna().any():  # true if there is at least 1 Nan value
#         df[column] = df[column].fillna(0)

# print(df.isnull().any()) before this same line had some true output, now all rows return false

#4. DUPLICATES
#check if there are duplicates, in this case we dont have any
# if df.duplicated().any():
#     print("There is a duplicate") 

# else:
#     print("There are no duplicates")


#5. DATA TYPES
# show all columns/rows to see all date types
# pd.set_option("display.max_rows", None) 
# pd.set_option("display.max_columns", None)

# check data types, in this case country and date are objects and the rest are float
# print(df.dtypes)


#6. NON-SENSICAL NAN VALUES

c_with_nan = [column for column in df.columns if df[column].isna().any()]

#an array of attributes which dont make sense to be NaN in any case
noNan = ["country", "date", "code", "continent", "population"]


#code continent population have nan values

# Checking NaN values for specific columns
for column in ['code', 'continent', 'population']:
    nan_count = df[column].isna().sum()
    # print(f"{column} has {nan_count} NaN values")

#when code is NaN the value in country is not a country but a region , like World excl. China, South Korea, Japan and Sing
# print(df[df["code"].isna()][["country" , "code"]])

#move rows with regions to a different data frame 
#6.1 MOVE WORLD AND ASIA ROWS TO A DIFFERENT TABLE (if later we need this data)
world_df = df[df["country"].str.contains("World")]
world_df.reset_index(drop=True, inplace = True) #reset indexes in the new table

asia_df = df[df["country"].str.contains("Asia")]
asia_df.reset_index(drop = True, inplace=True)

df = df[~df["country"].str.contains("World")].copy() #~ negates (excludes)
df = df[~df["country"].str.contains("Asia")].copy()


#Change NaN under code of Engalnd to GB 
df.loc[df["country"] == "England", "code"] = "GB-ENG"

#Remove England & Wales records
df = df[~(df["country"] == "England & Wales")]

#Remove Olympics records
df =df[~(df["country"].str.contains("Olympics"))]
df.loc[df["country"] == "Wales", "code"] = "GB-CYM"

#move income records to another table
income_df = df[df["country"].str.contains("income")]
income_df.reset_index(drop = True, inplace=True)
df = df[~df["country"].str.contains("income")]


df.loc[df["country"] == "Northern Ireland", "code"] ="GB-NIR"
df.loc[df["country"] == "Scotland", "code"] ="GB-SCT"


#6.2 REMOVE ROWS WITH 100% MISSING ATTRIBUTES 
# Group data by country
grouped = df.groupby("country")

# Prepare a result dictionary
country_nan_columns = {}

# Go through each country group
threshold_percentage = 0.5  # 50% threshold

# Group by country
grouped = df.groupby("country")
country_nan_columns = {}

for country, group in grouped:
    total_rows = len(group)
    count_100_nan = 0
    total_columns = len(df.columns) - 2  # Exclude 'country' and 'date' maybe

    for column in df.columns:
        if column in ["country", "date"]:  # Skip identifier columns
            continue
        
        num_nan = group[column].isna().sum()
        if num_nan == total_rows:
            count_100_nan += 1
    
    country_nan_columns[country] = count_100_nan / total_columns  # store % of fully NaN columns

# Now find countries to delete
countries_to_remove = [country for country, perc in country_nan_columns.items() if perc > threshold_percentage]

#remove countries_to_remove
df = df[~df["country"].isin(countries_to_remove)]

#check what attributes have values NaN
# count = 0
# for column in df.columns:
#     if(df[column].isna().any()):
#         count+=1
#         print(count ,column , df[column].isna().sum())
#these columns would  be appropriate to replace 0 if NaN
columns_to_replace_with_zero = ['total_cases', 'new_cases', 'total_deaths', 'new_deaths']

df.loc[:, columns_to_replace_with_zero] = df[columns_to_replace_with_zero].fillna(0)

df = df.copy()

#these columns would  be appropriate to replace median if NaN
columns_to_fill_with_median = ['population', 'gdp_per_capita', 'hospital_beds_per_thousand', 'human_development_index', 'extreme_poverty', 'diabetes_prevalence']

for column in columns_to_fill_with_median:
    medians = df.groupby("country")[column].transform("median")
    df[column] = df[column].fillna(medians)



#leave as it is
columns_to_leave_as_nan = ['population']

# #7 OUTLIERS


# make a copy to not touch the original df
df_cleaned = df.copy()

# group by country for accuracy
cleaned_groups = []

for country, group in df_cleaned.groupby("country"):
    for column in group.columns:
        if pd.api.types.is_numeric_dtype(group[column]):
            Q1 = group[column].quantile(0.25)
            Q3 = group[column].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            # filter out rows outside the bounds for this column
            group = group[(group[column] >= lower_bound) & (group[column] <= upper_bound)]
    cleaned_groups.append(group)

# back to a single df
df_cleaned = pd.concat(cleaned_groups).reset_index(drop=True)

# write to a new csv
df_cleaned.to_csv('cleaned_data.csv', index=False)

# # #OR REPLACE OUTLIERS WITH MEDIAN VALUE


# df_cleaned = df.copy()
#
# for country, group in df_cleaned.groupby("country"):
#     for column in df_cleaned.columns:
#         if group[column].isna().all():
#             continue
#         if pd.api.types.is_numeric_dtype(group[column]):
#             Q1 = group[column].quantile(0.25)
#             Q3 = group[column].quantile(0.75)
#             IQR = Q3 - Q1
#             lower_bound = Q1 - 1.5 * IQR
#             upper_bound = Q3 + 1.5 * IQR
#
#             median_value = group[column].median()
#             indices = group.index
#             # replace each outlier with a median
#             for idx in indices:
#                 value = df_cleaned.at[idx, column]
#
#                 if pd.notna(value) and (value < lower_bound or value > upper_bound):
#                     df_cleaned.at[idx, column] = median_value
#
# # index reset
# df_cleaned.reset_index(drop=True, inplace=True)
#
# df_cleaned.to_csv('cleaned_data.csv', index=False)
#
# # Print the cleaned dataframe
# # print(df_cleaned)

asia_df["date"] = pd.to_datetime(asia_df["date"])
asia_df["year"] = asia_df["date"].dt.year

max_cases = asia_df.loc[asia_df.groupby("year")["new_cases"].idxmax(), ["year", "date", "new_cases"]]

max_deaths = asia_df.loc[asia_df.groupby("year")["new_deaths"].idxmax(), ["year", "date", "new_deaths"]]

# displaying results
print(max_cases.sort_values("year"))
print(max_deaths.sort_values("year"))

# saving the results in a csv format
max_cases.to_csv('max_cases_per_year.csv', index=False)
max_deaths.to_csv('max_deaths_per_year.csv', index=False)

plot_df = asia_df.dropna(subset=["new_cases", "new_deaths"])

# figure for plotting
plt.figure(figsize=(14, 6))

# line for new cases
plt.plot(plot_df["date"], plot_df["new_cases"], label="New Cases", color="blue")

# peaks for new cases
plt.scatter(max_cases["date"], max_cases["new_cases"], color="red", label="Peak Cases", zorder=5)

# labels for peak new cases with slight offset
for i, row in max_cases.iterrows():
    plt.text(row["date"], row["new_cases"] + 2000, f"{row['date'].date()}\n{int(row['new_cases'])}", fontsize=8, color="red", ha='center')

# titles and labels
plt.title("COVID-19 in Asia: Daily New Cases with Yearly Peaks")
plt.xlabel("Date")
plt.ylabel("Count")
plt.legend()
plt.grid(True)
plt.tight_layout()

# showing another plot for new cases
plt.show()

# plot for new deaths
plt.figure(figsize=(14, 6))

# line for new deaths
plt.plot(plot_df["date"], plot_df["new_deaths"], label="New Deaths", color="gray", alpha=0.8)

# peaks for new deaths
plt.scatter(max_deaths["date"], max_deaths["new_deaths"], color="red", label="Peak Deaths", zorder=5)

# labels for peak new deaths with slight offset
for i, row in max_deaths.iterrows():
    plt.text(row["date"], row["new_deaths"] + 2000, f"{row['date'].date()}\n{int(row['new_deaths'])}", fontsize=8, color="red", ha='center')

# titles and labels
plt.title("COVID-19 in Asia: Daily New Deaths with Yearly Peaks")
plt.xlabel("Date")
plt.ylabel("Count")
plt.legend()
plt.grid(True)
plt.tight_layout()

# showing the plot for new deaths
plt.show()

target_countries = ["Brazil", "Indonesia", "Nigeria", "Pakistan", "United States"]
df = df[df["country"].isin(target_countries)]

df = df.dropna(subset=["new_cases", "new_deaths"])

# finding peaks in the countries
peak_data = []
for country, group in df.groupby("country"):
    peak_cases = group.loc[group["new_cases"].idxmax()]
    peak_deaths = group.loc[group["new_deaths"].idxmax()]
    peak_data.append({
        "country": country,
        "peak_cases_date": peak_cases["date"],
        "peak_cases": peak_cases["new_cases"],
        "peak_deaths_date": peak_deaths["date"],
        "peak_deaths": peak_deaths["new_deaths"]
    })

# creating a df
peaks_df = pd.DataFrame(peak_data)
print(peaks_df)

# saving as csv
peaks_df.to_csv("covid_peak_data_selected_countries.csv", index=False)

# subpolts
fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(14, 6))
plt.style.use("ggplot")

# sorting the peaks
peaks_df_sorted_cases = peaks_df.sort_values("peak_cases", ascending=True)
peaks_df_sorted_deaths = peaks_df.sort_values("peak_deaths", ascending=True)

# graph of cases
axes[0].barh(peaks_df_sorted_cases["country"], peaks_df_sorted_cases["peak_cases"], color="blue")
axes[0].set_title("Peak Daily New COVID-19 Cases")
axes[0].set_xlabel("Number of Cases")
for i, (value, date) in enumerate(zip(peaks_df_sorted_cases["peak_cases"], peaks_df_sorted_cases["peak_cases_date"])):
    axes[0].text(value, i, f"{int(value):,}\n{date}", va='center', ha='left', fontsize=8)

# graph of deaths
axes[1].barh(peaks_df_sorted_deaths["country"], peaks_df_sorted_deaths["peak_deaths"], color="red")
axes[1].set_title("Peak Daily New COVID-19 Deaths")
axes[1].set_xlabel("Number of Deaths")
for i, (value, date) in enumerate(zip(peaks_df_sorted_deaths["peak_deaths"], peaks_df_sorted_deaths["peak_deaths_date"])):
    axes[1].text(value, i, f"{int(value):,}\n{date}", va='center', ha='left', fontsize=8)

plt.tight_layout()
plt.show()

#8 WRITE WORLD AND ASIA DATA INTO A DIFFERENT CSV FILE (if later needed for data analysis)
asia_df.to_csv("asia.csv")
# world_df.to_csv("world.csv")
