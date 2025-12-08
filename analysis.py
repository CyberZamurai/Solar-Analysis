import sqlite3
import matplotlib.pyplot as plt
import math

conn = sqlite3.connect('DB')
cursor = conn.cursor()
# lithium ion battery $ price per kwh
BATTERYPRICE = 120 
# solar panel $ price per kw            
PANELPRICE = 100
# overhead price  , expressed as a % of the system
OVERHEADPRICE = 20
# price of electricity, expressed as $/kwh
ELECTRICITYPRICE  = 60/300
# Electricity bill, expressed as list of monthly units consumed the last year
ELECTRIC_BILL = [100 for x in range(12)]
# Max Battery Cycles
MAXBATTERYCYCLES = 3500
# Panel life span in years
SOLARPANEL_LIFESPAN = 25

def get_solar_data(cityName : str) -> tuple:
    #extract max discharge and charge rate based on average daily consumption
    command = f'''select round(max({cityName}.acOutput - e.avgDailyProd)/1000,3),
    round(abs(min({cityName}.acOutput - e.avgDailyProd))/1000,3) 
    from (select avg(acOutput) as avgDailyProd 
    from {cityName} group by Month,Day) as e,{cityName};'''
    maxCharge,maxDischarge = cursor.execute(command).fetchone()

    #print('Max charge',maxCharge,'kw')
    #print('Max discharge',maxDischarge,'kw')
    
    # select the total discharge(taking into account 
    # constant consumption) per day
    # find the highest discharge 
    # this will give you the required size of the battery
    # DO NOT TOUCH THIS
    command = '''select round(ceil(abs(min(p.shortfall)))/1000,3) from (select sum(d.mainOut) as shortfall
    from (select (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from (select 
    avg(acOutput) over (partition by Day) as AvgOut, acOutput,Month,Day from 
    multan) as e) as d where d.mainOut < 0 group by d.Month,d.Day) as p ;'''
    idealBatterySize = cursor.execute(command).fetchone()[0]
    #print('ideal battery size',idealBatterySize,'kwh')

    # This will show you the yearly shortfall of units for a given system size
    # replace 3000 with your production
    command = f'''select round(sum(case when  p.umain > ? then  p.umain-? else 0 end)/1000,3)
    from (select abs(sum(d.mainOut)) as umain from (select 
    (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from 
    (select avg(acOutput) over (partition by Day) as AvgOut, acOutput,
    Month,Day from {cityName}) as e) as d where d.mainOut < 0 group by d.Month,
    d.Day) as p ;'''
    noBatterySizes =  10
    batterySizes = [(idealBatterySize*1000/noBatterySizes)*x for x in range(1,noBatterySizes+1)]
    systemShortFalls = []
    for batterySize in batterySizes:
        systemShortFalls.append(cursor.execute(command,(batterySize,batterySize)).fetchone()[0])
    
    #for shortfall in systemSizeShortFalls:
    #    print(shortfall,'kwh')
    #print(cursor.execute(command,(3000,3000)).fetchone())
    #GET the total yearly production
    command = f'''select round(sum(acOutput)/1000,3) from {cityName}'''
    yearlyProduction = cursor.execute(command).fetchone()[0]
    return (yearlyProduction,maxDischarge,maxCharge,idealBatterySize,systemShortFalls)  


def analyse_data(data : tuple):
    figure,ax = plt.subplots(3,1)
    # plot system size (kwh) vs shortfall (%) as a percentage of yearly production
    ax[0].plot([data[3]*(x/len(data[-1])) for x in range(1,len(data[-1])+1)],[(shortfall/data[0])*100 for shortfall in data[-1]])
    ax[0].set_xlabel('Battery Size (kwh)')
    ax[0].set_ylabel('Annual shortfall (as % of total)')
    ax[0].set_yticks([x for x in range(0,70,10)])
    
    solarSizeCoefficient = round(sum(ELECTRIC_BILL) / data[0],2)
    # Determine the size of the solar system required
    batteryCost = BATTERYPRICE * data[-2]
    panelCost = PANELPRICE * solarSizeCoefficient
    overHeadCost  = (panelCost + batteryCost)* (OVERHEADPRICE/100)
    totalSystemCost = batteryCost + panelCost + overHeadCost                                                            
    yearlySaving = round(sum(ELECTRIC_BILL)*ELECTRICITYPRICE,1) 
    print("Your system size should be",solarSizeCoefficient,'kw')
    print("Your battery size should be",data[-2] * solarSizeCoefficient,'kwh')
    print("The optimal yearly production of your solar system should be",data[0],"kwh")

    breakEvenYears = totalSystemCost/yearlySaving
    breakEvenMonths = math.ceil((breakEvenYears - math.trunc(breakEvenYears)) * 12)
    breakEvenYears = math.trunc(breakEvenYears)

    if breakEvenYears < 1: 
        print(f"Your solar system will break even in {breakEvenMonths} months")
    else:
        print(f"Your solar system will break even in {breakEvenYears} years and {breakEvenMonths} months")
    # Show Earnings over system lifespan             
    # System lifespan (months)
    batteryLifeSpan = round((MAXBATTERYCYCLES / 365))
    panelLifeSpan = SOLARPANEL_LIFESPAN
    systemLifeSpan = 0 
    if batteryLifeSpan > panelLifeSpan:
        systemLifeSpan = panelLifeSpan
    else:
        systemLifeSpan = batteryLifeSpan
    # earnings in months
    totalSaving = (systemLifeSpan*yearlySaving)-totalSystemCost
    # price information
    print("Your total solar system cost is $",totalSystemCost)
    print("Your annual savings will be $",yearlySaving)
    print("Your total savings will be $",totalSaving)
    print("Your return on investment will be",round((totalSaving/totalSystemCost)*100,1),'%')
    # display monthly production and monthly consumption in a bar graph
    months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct'
              ,'Nov','Dec']

    monthlyProduction = [x*200 for x in range(1,13)]  
    monthlyConsumption = [100 for x in range(12)]  
    production, = ax[1].plot(months,monthlyProduction)
    consumption, = ax[1].plot(months,monthlyConsumption)
    ax[1].legend([production,consumption],['A','B'])

    #ax[2].pie([panelCost,batteryCost,overHeadCost],labels = ['Panel Cost','Battery Cost','Overhead Cost'],autopct = '%.1f%%')
    ax[2].pie([panelCost,batteryCost],labels = ['Panel Cost','Battery Cost'],autopct = '%.1f%%')
    plt.show()
if __name__ == '__main__':
    data = get_solar_data('multan')
    analyse_data(data)
    plt.show()
