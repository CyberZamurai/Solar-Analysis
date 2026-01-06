import sqlite3
import matplotlib.pyplot as plt
import math
import csv

# lithium ion battery $ price per kwh
BATTERYPRICE = 120 
# solar panel $ price per kw            
PANELPRICE = 100
# overhead price  , expressed as a % of the system
OVERHEADPRICE = 20
# price of electricity, expressed as $/kwh
ELECTRICITYPRICE  = 60/300
# Electricity bill, expressed as list of monthly units consumed the last year
try:
    with open('bill.csv','r') as billFile: 
        ELECTRIC_BILL = []
        for month,units in csv.DictReader(billFile).reader:
            ELECTRIC_BILL.append(units)

        ELECTRIC_BILL = ELECTRIC_BILL[1:]
        ELECTRIC_BILL = [int(bill) for bill in ELECTRIC_BILL]
        if len(ELECTRIC_BILL) != 12:
            print('Please enter your electric bill for all 12 months')
except:
    print("Could not load your electric bill" \
    "resorting to defaults")
    ELECTRIC_BILL = [200 for x in range(12)]

# Max Battery Cycles
MAXBATTERYCYCLES = 3500
# Panel life span in years
SOLARPANEL_LIFESPAN = 25

class SolarSystem:
    """Represents the attributes of a 1KW solar system for a given location"""
    def __init__(self,conn : sqlite3.Connection, cityName : str) -> None:
        self.cursor = conn.cursor()
        self.solarArraySize : float = 0
        self.maxCharge : float  = 0
        self.maxDischarge : float = 0
        self.idealBatterySize : float = 0
        self.yearlyProduction : float= 0 
        self.systemShortFalls : list[float] = []
        self.monthlyProduction : list[float] = []
        self.batteryLessMonthlyProduction : list[float] = []
        self.cityName : str = cityName
        self.batteryLessProduction : float = 0
        self.process_data(20)

    def get_charge_and_discharge(self)-> tuple[float,float]:
        """Returns the maximum charge and discharge rate of the solar battery
        in a year"""
        command = f'''select round(max({self.cityName}.acOutput - e.avgDailyProd)/1000,3),
        round(abs(min({self.cityName}.acOutput - e.avgDailyProd))/1000,3) 
        from (select avg(acOutput) as avgDailyProd 
        from {self.cityName} group by Month,Day) as e,{self.cityName};'''
        return self.cursor.execute(command).fetchone()

    def get_ideal_battery_size(self) -> float:
        """Returns the battery size which will ensure no shortfall"""

        command = f'''select round(ceil(abs(min(p.shortfall)))/1000,3) from (select sum(d.mainOut) as shortfall
        from (select (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from (select 
        avg(acOutput) over (partition by Day) as AvgOut, acOutput,Month,Day from 
        {self.cityName}) as e) as d where d.mainOut < 0 group by d.Month,d.Day) as p ;'''
        return self.cursor.execute(command).fetchone()[0]

    def get_shortfalls(self,noBatterySizes) -> list[float]:
        """Returns the monthly shortfalls for the increments of the battery size
        noBatterySizes determines how many increments there should be"""

        command = f'''select round(sum(case when  p.umain > ? then  p.umain-? else 0 end)/1000,3)
        from (select abs(sum(d.mainOut)) as umain from (select 
        (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from 
        (select avg(acOutput) over (partition by Day) as AvgOut, acOutput,
        Month,Day from {self.cityName}) as e) as d where d.mainOut < 0 group by d.Month,
        d.Day) as p ;'''
        self.batterySizes = [(self.idealBatterySize*1000/noBatterySizes)*x for x in range(1,noBatterySizes+1)]
        systemShortFalls = []
        for batterySize in self.batterySizes:
            systemShortFalls.append(self.cursor.execute(command,(batterySize,batterySize)).fetchone()[0])
        return systemShortFalls

    def get_yearly_production(self) -> float:
        """Returns the annual production of the solar system"""
        command = f'''select round(sum(acOutput)/1000,3) from {self.cityName}'''
        return self.cursor.execute(command).fetchone()[0] 

    def get_solar_size_coefficient(self) -> float:
        """Gets the solar size cofficient by matching system production with
        given bill"""
        return round(sum(ELECTRIC_BILL) / self.yearlyProduction,2)

    def get_no_battery_production(self) -> float:
        command = f'''select round(sum(case when  p.umain > ? then  p.umain-? else 0 end)/1000,3)
        from (select abs(sum(d.mainOut)) as umain from (select 
        (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from 
        (select avg(acOutput) over (partition by Day) as AvgOut, acOutput,
        Month,Day from {self.cityName}) as e) as d where d.mainOut < 0 group by d.Month,
        d.Day) as p ;'''
        return self.cursor.execute(command,(0,0)).fetchone()[0]
    def get_monthly_production(self) -> tuple[list[float],list[float]]:
        command = f'''select sum(acOutput)/1000 from {self.cityName} group by Month;'''
        # Get the monthly production
        monthlyProduction : list[float] =[]
        for month in self.cursor.execute(command).fetchall():
            monthlyProduction.append(month[0])

        command = f'''select abs(sum(adj.adjAvg)/1000) from (select acOutput-avg(acOutput) over (Partition by Month,Day) as 
        adjAvg,Month from {self.cityName}) as adj where adj.adjAvg <= 0 group by adj.Month;'''
        batteryLessMonthlyProduction : list[float]=[]
        # Get the battery less production for each month
        for shortfall,monthProd in zip(self.cursor.execute(command).fetchall(),monthlyProduction):
            batteryLessMonthlyProduction.append(monthProd-shortfall[0])

        return (monthlyProduction,batteryLessMonthlyProduction)

    def process_data(self,noBatterySizes:int):
        """Populate all fields from the Database
        method call order matters"""
        self.monthlyProduction,self.batteryLessMonthlyProduction=self.get_monthly_production()
        self.yearlyProduction = self.get_yearly_production()

        self.maxCharge,self.maxDischarge = self.get_charge_and_discharge()
        self.idealBatterySize = self.get_ideal_battery_size() 
        self.systemShortFalls = self.get_shortfalls(noBatterySizes)
        self.batteryLessProduction = self.get_no_battery_production()
class PriceInfo:
    def scale_list(self,listToMul : list) -> list:
        for x in range(len(listToMul)):
             listToMul[x] *= self.solarSizeCoefficient
        return listToMul

    def __init__(self,solarSystem :SolarSystem , HasBattery:bool = True) -> None:
        # system related info
        self.hasBattery = HasBattery                    
        self.solarSystem = solarSystem
        self.solarSizeCoefficient = round(sum(ELECTRIC_BILL) / self.solarSystem.yearlyProduction,2)
        self.idealBatterySize = self.solarSystem.idealBatterySize * self.solarSizeCoefficient
        self.solarArraySize = self.solarSizeCoefficient
        self.maxCharge = self.solarSystem.maxCharge * self.solarSizeCoefficient
        self.maxDischarge = self.solarSystem.maxDischarge * self.solarSizeCoefficient
        self.shortFalls = self.scale_list(self.solarSystem.systemShortFalls)
        self.batterySizes = self.solarSystem.batterySizes[:]
        self.noBatteryProduction = self.solarSystem.batteryLessProduction * self.solarSizeCoefficient
        if HasBattery:
            self.monthlyProduction = self.scale_list(self.solarSystem.monthlyProduction[:])
        else:
            self.monthlyProduction = self.scale_list(self.solarSystem.batteryLessMonthlyProduction[:])

        self.yearlyProduction = sum(self.monthlyProduction) 
        self.batteryLessMonthlyProduction = self.scale_list(self.solarSystem.batteryLessMonthlyProduction[:])

        self.monthlyConsumption = ELECTRIC_BILL
        for x in range(len(self.batterySizes)):
            self.batterySizes[x] *= self.solarSizeCoefficient
            self.batterySizes[x] /= 1000 
            self.batterySizes[x] = round(self.batterySizes[x]) 

        # system related costs
        if HasBattery:
            self.batteryCost = BATTERYPRICE * self.idealBatterySize
        else:
            self.batteryCost = 0
        self.panelCost = PANELPRICE * self.solarSizeCoefficient 
        self.overHeadCost  = (self.panelCost + self.batteryCost)* (OVERHEADPRICE/100)
        self.yearlySaving = round(sum(self.monthlyProduction)*ELECTRICITYPRICE,1) 
        self.totalSystemCost = round(self.batteryCost + self.panelCost + self.overHeadCost,2)                                                               

        #Return on investment
        self.breakEvenYears = self.totalSystemCost/self.yearlySaving
        self.breakEvenMonths = math.ceil((self.breakEvenYears - math.trunc(self.breakEvenYears)) * 12)
        self.breakEvenYears = math.trunc(self.breakEvenYears)

        batteryLifeSpan = round((MAXBATTERYCYCLES / 365))
        panelLifeSpan = SOLARPANEL_LIFESPAN
        self.systemLifeSpan = 0 
        if HasBattery:
            if batteryLifeSpan > panelLifeSpan:
                self.systemLifeSpan = panelLifeSpan
            else:
                self.systemLifeSpan = batteryLifeSpan
        else:
            self.systemLifeSpan = panelLifeSpan
        # earnings in months
        self.totalSaving = round((self.systemLifeSpan*self.yearlySaving)-self.totalSystemCost,2)
        self.returnOnInvestment = round((self.totalSaving/self.totalSystemCost)*100,1)

class Analysis:
    def __init__(self,priceInfo : PriceInfo) -> None:
        self.figure,self.ax = plt.subplots(3,1)
        self.priceInfo = priceInfo
        self.months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct'
              ,'Nov','Dec']

    def print_general_system_info(self):
        print("Your system size should be",self.priceInfo.solarArraySize,'kw')
        if self.priceInfo.hasBattery:
            print("Your battery size should be",round(self.priceInfo.idealBatterySize,2),'kwh')
        print("The optimal yearly production of your solar system should be",self.priceInfo.yearlyProduction,"kwh")

        if self.priceInfo.breakEvenYears < 1: 
            print(f"Your solar system will break even in {self.priceInfo.breakEvenMonths} months")
        else:
            print(f"Your solar system will break even in {self.priceInfo.breakEvenYears} years and {self.priceInfo.breakEvenMonths} months")
        # price information
        print("Your total solar system cost is $",self.priceInfo.totalSystemCost)
        print("Your annual savings will be $",self.priceInfo.yearlySaving)
        print("Your total savings will be $",self.priceInfo.totalSaving)
        print("Your return on investment will be",self.priceInfo.returnOnInvestment,'%')

    def plot_battery_size_against_shortfall(self):
        # battery size on x axis
        self.ax[0].plot(self.priceInfo.batterySizes,[(shortfall/self.priceInfo.yearlyProduction)*100 for shortfall in self.priceInfo.shortFalls])
        self.ax[0].set_xlabel('Battery Size (kwh)')
        self.ax[0].set_ylabel('Annual shortfall (as % of total)')
        self.ax[0].set_yticks([x for x in range(0,70,10)])    

    def show_system_price_pie_chart(self):
        priceInfo = self.priceInfo
                #ax[2].pie([panelCost,batteryCost,overHeadCost],labels = ['Panel Cost','Battery Cost','Overhead Cost'],autopct = '%.1f%%')
        self.ax[2].pie([priceInfo.panelCost,priceInfo.batteryCost],labels = ['Panel Cost','Battery Cost'],autopct = '%.1f%%')

    def show_monthly_production_and_consumption(self):
        #
        production, = self.ax[1].plot(self.months,self.priceInfo.monthlyProduction)
        productionBat, = self.ax[1].plot(self.months,self.priceInfo.batteryLessMonthlyProduction)
        consumption, = self.ax[1].plot(self.months,ELECTRIC_BILL)
        self.ax[1].legend([production,productionBat,consumption],['Solar+Bat','Solar','Consumption'],loc =  'upper right')
        self.ax[1].set_xlabel('Months')
        self.ax[1].set_ylabel('Monthly production (kwh)')
        #plt.bar())
    def show_info(self):
        self.plot_battery_size_against_shortfall()
        self.print_general_system_info()
        self.show_system_price_pie_chart()
        self.show_monthly_production_and_consumption()
        #plt.show()

def show_analysis(conn : sqlite3.Connection,cityName : str, HasBattery:bool  = True) -> Analysis:
    conn = sqlite3.connect('DB')
    solarsystem = SolarSystem(conn,cityName)
    priceInfo = PriceInfo(solarsystem, HasBattery = HasBattery)
    analysis = Analysis(priceInfo)
    analysis.show_info()
    return analysis

if __name__ == '__main__':
    conn = sqlite3.connect('DB')
    solarsystem = SolarSystem(conn,'multan')
    priceInfo = PriceInfo(solarsystem)
    analysis = Analysis(priceInfo)
    analysis.show_info()
