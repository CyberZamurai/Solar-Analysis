import requests
from DB import DB
import DataFetcher
import Analysis
import time
# get the location if possible
try : 
    location = requests.get('http://ipinfo.io').json()
    print(f'Your location is {location['country']}, {location['city']}')
except:
    print('Could not determine your location')
    location = {'country':'Switzerland',
                'city':'Basel'}
    print(f"Defaulting to {location['country']}, {location['city']}")
finally:
    location['country'] = location['country'].lower()
    location['city'] = location['city'].lower()

# init table for the current location
db = DB(location['city'])
db.init_db()

# Refresh CSV with current location
if db.update_db() == False:
    DataFetcher.get_csv(location=f"{location['country']},{location['city']}")    
    time.sleep(1)
    if db.update_db() == False:
        print('Could not update location data with current ' \
        'location for some reason \n Aborting')
        exit()
# CSV Data exists and DB has been updated
print('DB populated with correct data')
# Present the Analysis
Analysis.show_analysis(db.conn,location['city'])