import json
import requests
import pandas as pd

# Setup of BLS path for dictionary
BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
BLS_API_KEY = "5366677a138a40ef916703b24bc5094e"

#Dictionary of all needed varibales for the project included
BLS_SERIES = {
    "CES0000000001": "Total Nonfarm Employment",
    "LNS14000000":   "Civilian Unemployment Rate",
    "CES6562440001": "Child Care Services Employment",
    "CES6562440003": "Child Care Avg. Hourly Earnings",
    "LNS11300062":   "Prime-Age Women's LFPR (25-54)",
    "LNS11300061":   "Prime-Age Men's LFPR (25-54)",
    "CUSR0000SEEB03": "CPI: Day Care and Preschool",
    "OEUN000000062441039901113": "Childcare Workers (Child Daycare Services)",
    "OEUN000000000000039901113": "Childcare Workers (All Settings Median)",
    "OEUN000000061100025201113": "Preschool Teachers (School Districts / Educational Services)",
    "OEUN000000000000025201213": "Kindergarten Teachers (Except Special Education)",
    "OEUN000000000000025202113": "Elementary School Teachers (Except Special Education)",
}


#Api request as seen on the BLS website using post formatting 
def fetch_bls_series(series_ids, start_year, end_year):
    headers = {"Content-type": "application/json"}
    data = json.dumps({
        "seriesid": series_ids,
        "startyear": start_year,
        "endyear": end_year,
        "registrationkey": BLS_API_KEY,
    })

    response = requests.post(BLS_API_URL, data=data, headers=headers, timeout=30)
    response.raise_for_status()
    json_data = json.loads(response.text)

    return json_data["Results"]["series"]


#the bls sent back a nested dictionary with monthly numbers locatred in "data", additionally everything is a string which is a problem
# additionally each year has a month 13 which is the annual average so those are filtered out 
# Usedgiv for loop to turn into dataframe then append onto end of list
def parse_bls_series(raw_series, labels_map):
    frames = []
    for s in raw_series:
        if len(s["data"]) == 0:
            print("No data returned for:", s["seriesID"])
            continue
        temp = pd.DataFrame(s["data"])
        temp["series_id"] = s["seriesID"]
        temp["value"] = pd.to_numeric(temp["value"], errors="coerce")

        is_monthly = temp["period"].str.startswith("M") & (temp["period"] != "M13")
        temp = temp[is_monthly | (temp["period"] == "A01")].copy()
        month_str = temp["period"].where(temp["period"].str.startswith("M"), "M05").str.slice(1, 3)
        temp["date"] = pd.to_datetime(temp["year"] + "-" + month_str + "-01")
        temp = temp.sort_values("date").reset_index(drop=True)

        # Interpolate single-month shutdown gaps on this individual series
        temp["value_clean"] = temp["value"].interpolate(method="linear", limit=1)
        frames.append(temp)

    df = pd.concat(frames, axis=0).reset_index(drop=True)
    df["metric"] = df["series_id"].map(labels_map)
    return df[["series_id", "metric", "year", "period", "date", "value", "value_clean"]]


# want all 12 variables from our time frame, into a dataframe, then saved as a csv file 
series_ids = list(BLS_SERIES.keys())
bls_raw = fetch_bls_series(series_ids, "2007", "2026")
bls = parse_bls_series(bls_raw, BLS_SERIES)
bls.to_csv("bls.csv", index=False)
