
from Analysis import PriceInfo
import csv

"""This Script Generates the necessary data for PowerBI"""

def get_pay_back_period_string(years : int , months : int) -> str:
    """Returns the correct pay back period string given payback period"""
    # FOR THE LOVE OF GOD, THIS IS A QUICK SOLUTION THROWN TOGETHER
    # TODO: FIX THIS
    # Year and month 
    if years == 1 and months == 1 : 
        return f"{years} year and {months} month"
    #year and months
    elif years == 1 and months > 1:
        return f"{years} year and {months} months"
    #years and months
    elif years > 1 and months > 1:
        return f"{years} years and {months} months"
    #years and month
    elif years == 0 and months > 1:
        return f"{months} months"
    # years
    elif years > 1 and months == 0:
        return f"{years} years"
    # year
    elif years == 1 and months == 0:
        return f"{years} year"
    # months
    elif years == 0 and months > 1:
        return f"{months} months"
    #month
    elif years == 0 and months == 1:
        return f"{months} month"
    else: 
        return "Err"
def save_BI_info(analysis : dict,location : dict):
    #Get all attribute Values

    # Save attribute Values for system with battery 
    object : PriceInfo = analysis['battery'].priceInfo

    with open('PowerBI/withBattery.csv','w') as file:

        attributesDict = {}

        attributesDict['InitialCost'] = object.totalSystemCost
        attributesDict['TotalSavings'] = object.totalSaving
        # This is so ROI is correctly displayed as a percentage in PowerBI
        attributesDict['ROI'] = object.returnOnInvestment / 100
        attributesDict['OptimalSystemSize'] = object.solarSizeCoefficient
        attributesDict['OptimalBatterySize'] = object.idealBatterySize
        attributesDict['AnnualProduction'] = object.yearlyProduction
        attributesDict['PanelCost'] = object.panelCost
        attributesDict['BatteryCost'] = object.batteryCost
        attributesDict['OverheadCost'] = object.overHeadCost
        attributesDict['AnnualSavings'] = object.yearlySaving
        attributesDict['LifeSpan'] = object.systemLifeSpan
        attributesDict['MaxDischarge'] = object.maxDischarge
        attributesDict['MaxCharge'] = object.maxCharge

        writer = csv.writer(file)
        writer.writerow(['Attribute','value'])

        for attribute,value in attributesDict.items():
            writer.writerow([attribute,value])
    # Save attribute values for solar system without battery
    object : PriceInfo = analysis['noBattery'].priceInfo

    with open('PowerBI/withoutBattery.csv','w') as file:

        attributesDict = {}

        attributesDict['InitialCost'] = object.totalSystemCost
        attributesDict['TotalSavings'] = object.totalSaving
        # This is so ROI is correctly displayed as a percentage in PowerBI
        attributesDict['ROI'] = object.returnOnInvestment / 100
        attributesDict['OptimalSystemSize'] = object.solarSizeCoefficient
        attributesDict['OptimalBatterySize'] = object.idealBatterySize
        attributesDict['AnnualProduction'] = object.yearlyProduction
        attributesDict['PanelCost'] = object.panelCost
        attributesDict['BatteryCost'] = object.batteryCost
        attributesDict['OverheadCost'] = object.overHeadCost
        attributesDict['AnnualSavings'] = object.yearlySaving
        attributesDict['LifeSpan'] = object.systemLifeSpan

        writer = csv.writer(file)
        writer.writerow(['Attribute','value'])

        for attribute,value in attributesDict.items():
            writer.writerow([attribute,value])

    object : PriceInfo = analysis['battery'].priceInfo
    # Save series in their own csv
    # Monthly production vs monthly consumption
    #months = ['January','February','March','April','May','June','July','August',
    #          'September','October','November','December']
    months = [f'{x}/1/1' for x in range(1,13)] 
    with open('PowerBI/monthlyConsProd.csv','w') as file:
        writer = csv.writer(file)
        writer.writerow(['Month','MonthlyConsumption','MonthlyProduction','MonthlyProdNoBattery'])

        for monthConsumption,monthProduction,month,monthProductionNoBat in zip(object.monthlyConsumption,
            object.monthlyProduction,months,analysis['noBattery'].priceInfo.monthlyProduction):
            writer.writerow([month,monthConsumption,monthProduction,monthProductionNoBat])

    # Save single text values into their own table
    with open('PowerBI/singleValuesText.csv','w') as file:

        attributesDict = {}
        attributesDict['location'] = f"{location['country'].upper()}, {location['city'].title()}"
        attributesDict['PayBackPeriodBattery'] = get_pay_back_period_string(int(object.breakEvenYears),object.breakEvenMonths)
        object : PriceInfo = analysis['noBattery'].priceInfo
        attributesDict['PayBackPeriodWithoutBattery'] = get_pay_back_period_string(int(object.breakEvenYears),object.breakEvenMonths)
        writer = csv.writer(file)
        writer.writerow(['Attribute','value'])

        for attribute,value in attributesDict.items():
            writer.writerow([attribute,value])

