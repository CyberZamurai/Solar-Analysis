from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
import time
import os

def get_csv(location : str , HEADLESS : bool = True) -> int:
    prefs = {'download.default_directory' : os.getcwd()}
    print('Getting location data')
    chromeOptions = Options()
    chromeOptions.add_experimental_option("prefs",prefs)
    if HEADLESS:
        chromeOptions.add_argument('--headless=new')

    service = Service('../misc/chromedriver/chromedriver')
    browser = webdriver.Chrome(service=service,options=chromeOptions)
    browser.set_window_size(2560,1440)

    url = 'https://pvwatts.nrel.gov/' 

    browser.get(url)
    time.sleep(3)
    browser.find_element(By.CSS_SELECTOR,'#myloc').send_keys(location)
    browser.find_element(By.CSS_SELECTOR,'#go').click()
    time.sleep(3)
    browser.find_element(By.CSS_SELECTOR,'#arrowright').click()
    time.sleep(2)
    browser.find_element(By.CSS_SELECTOR,'#system_capacity').send_keys('\b1')
    browser.find_element(By.CSS_SELECTOR,'#arrowright').click()
    time.sleep(3)
    annualProduction = browser.find_element(By.CSS_SELECTOR,'#mainresult').text
    browser.find_element(By.CSS_SELECTOR,'#exportresults > a:nth-child(3)').click()
    while(not os.path.exists('pvwatts_hourly.csv')):
        time.sleep(3)

    annualProduction = annualProduction.strip(',')    
    try:
        annualProduction = int(annualProduction)
        return annualProduction
    except ValueError:
        return 0 