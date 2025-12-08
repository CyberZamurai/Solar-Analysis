import sqlite3
import csv
import io
from random import randint
conn = sqlite3.connect('DBUSSY')
cursor = conn.cursor()

def insert_into_db(cityName : str , dataPoint : dict) : 
    command = f"insert into {cityName} values(?,?,?,?,?)"
    cursor.execute(command,(dataPoint['Month'],dataPoint['Day'],
                dataPoint['Hour'],dataPoint['DC Array Output (W)'],
                dataPoint['AC System Output (W)']))

def create_city_table(cityName : str) -> str:
    return f"create table {cityName} (month integer,day integer,"\
            "hour integer,dcOutput real,acOutput real) strict;"
def init_db(city : str , RESETDB = False):
    if RESETDB:
        cursor.execute(f'drop table if exists {city}')
        print('DB Reset')
    # create a table for the current city if it does not exist
    if not cursor.execute(f"select count(name) > 0 from sqlite_"
                    f"master where type='table' and name=?;",
                    (city,)).fetchone()[0] == 1:
        print('Table for current location created')
        cursor.execute(create_city_table(city))

def populate_city(city : str) -> bool:
    # populate city table
    with open('pvwatts_hourly.csv','r') as pvwattsFile:
    # extract metadata
        lines = pvwattsFile.readlines()
        CsvCity = lines[1].removeprefix("\"Requested Location\",").strip().replace('\"','')
        if CsvCity != city:
            print('CSV data does not match current location')
            return False 
        # find the lines where the data begins
        for x in range(len(lines)):
            if lines[x] == '''"Month","Day","Hour","Beam Irradiance (W/m2)","Diffuse Irradiance (W/m2)","Ambient Temperature (C)","Wind Speed (m/s)","Albedo","Plane of Array Irradiance (W/m2)","Cell Temperature (C)","DC Array Output (W)","AC System Output (W)"\n''':
                #print(x)
                break
        # Convert the data from now on into a dictionary 
        # filter out the useless lines
        lines = lines[31:] 
        string = '' 
        for line in lines:
            string = string + line + '\n'
        # convert the result into a virtual file
        file = io.StringIO(string)
        # get a list of dictionaries out of the file
        hours = list(csv.DictReader(file))
        # filter all empty rows
        for hour in hours[:]:
            if hour["Month"] == '':
                hours.remove(hour)

        entries = cursor.execute(f'select count(*) from {city}').fetchone()[0]
        if entries == len(hours):
            print('Table has already been populated')
            return True

        # insert data into the db
        for hour in hours:
            insert_into_db(city,hour)

        # ensure all data points were entered
        entries = cursor.execute(f'select count(*) from {city}').fetchone()[0]
        if entries != len(hours):
            print("Not all data points could be inserted into the database")
        else:
            print('All data points have been inserted')
    conn.commit()
    return True

if __name__ == '__main__':
    init_db('multan')
    populate_city('multan')