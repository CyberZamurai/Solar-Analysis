import sqlite3
import csv
import io

class DB:
    def __init__(self,cityName : str) -> None:
        self.cityName = cityName
        self.conn = sqlite3.connect('DB')
        self.cursor = self.conn.cursor()

    def insert_into_db(self, dataPoint : dict) : 
        command = f"insert into {self.cityName} values(?,?,?,?,?)"
        self.cursor.execute(command,(dataPoint['Month'],dataPoint['Day'],
                    dataPoint['Hour'],dataPoint['DC Array Output (W)'],
                    dataPoint['AC System Output (W)']))

    def create_city_table(self) -> str:
        return f"create table {self.cityName} (month integer,day integer,"\
                "hour integer,dcOutput real,acOutput real) strict;"
    def init_db(self, RESETDB = False):
        '''Create a table for the city if it does not exist'''
        if RESETDB:
            self.cursor.execute(f'drop table if exists {self.cityName}')
            print('DB Reset')
        # create a table for the current city if it does not exist
        if not self.cursor.execute(f"select count(name) > 0 from sqlite_"
                        f"master where type='table' and name=?;",
                        (self.cityName,)).fetchone()[0] == 1:
            self.cursor.execute(self.create_city_table())

    def update_db(self) -> bool:
        '''Populates the DB from CSV file if the solar irradiance data for the 
        current city exists
        returns False if CSV file needs to updated with current location data'''
        # populate city table

        try:
            with open('pvwatts_hourly.csv','r') as pvwattsFile:
            # extract metadata
                lines = pvwattsFile.readlines()
                CsvCity = lines[1].removeprefix("\"Requested Location\",").strip().replace('\"','')
                if self.cityName not in CsvCity:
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

                entries = self.cursor.execute(f'select count(*) from {self.cityName}').fetchone()[0]
                if entries == len(hours):
                    return True

                # insert data into the db
                for hour in hours:
                    self.insert_into_db(hour)

                # ensure all data points were entered
                entries = self.cursor.execute(f'select count(*) from {self.cityName}').fetchone()[0]
                if entries != len(hours):
                    print("Not all data points could be inserted into the database")
                else:
                    print('All data points have been inserted')
        except FileNotFoundError:
            return False
        self.conn.commit()
        return True

if __name__ == '__main__':
    db = DB('multan')
    db.init_db()
    db.update_db()