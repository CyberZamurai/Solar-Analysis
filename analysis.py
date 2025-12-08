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
        self.cityName : str = cityName
        self.solarSizeCoefficient : float = 0
        self.process_data(10)

    def get_charge_and_discharge(self)-> tuple[float,float]:
        """Returns the maximum charge and discharge rate of the solar battery
        in a year"""
        command = f'''select round(max({self.cityName}.acOutput - e.avgDailyProd)/1000,3),
        round(abs(min({self.cityName}.acOutput - e.avgDailyProd))/1000,3) 
        from (select avg(acOutput) as avgDailyProd 
        from {self.cityName} group by Month,Day) as e,{self.cityName};'''
        return cursor.execute(command).fetchone()

    def get_ideal_battery_size(self) -> float:
        """Returns the battery size which will ensure no shortfall"""

        command = '''select round(ceil(abs(min(p.shortfall)))/1000,3) from (select sum(d.mainOut) as shortfall
        from (select (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from (select 
        avg(acOutput) over (partition by Day) as AvgOut, acOutput,Month,Day from 
        multan) as e) as d where d.mainOut < 0 group by d.Month,d.Day) as p ;'''
        return cursor.execute(command).fetchone()[0]

    def get_shortfalls(self,noBatterySizes) -> list[float]:
        """Returns the monthly shortfalls for the increments of the battery size
        noBatterySizes determines how many increments there should be"""

        command = f'''select round(sum(case when  p.umain > ? then  p.umain-? else 0 end)/1000,3)
        from (select abs(sum(d.mainOut)) as umain from (select 
        (e.acOutput-e.AvgOut) as mainOut,e.Day,e.Month from 
        (select avg(acOutput) over (partition by Day) as AvgOut, acOutput,
        Month,Day from {self.cityName}) as e) as d where d.mainOut < 0 group by d.Month,
        d.Day) as p ;'''
        batterySizes = [(self.idealBatterySize*1000/noBatterySizes)*x for x in range(1,noBatterySizes+1)]
        systemShortFalls = []
        for batterySize in batterySizes:
            systemShortFalls.append(cursor.execute(command,(batterySize,batterySize)).fetchone()[0])
        return systemShortFalls

    def get_yearly_production(self) -> float:
        """Returns the annual production of the solar system"""
        command = f'''select round(sum(acOutput)/1000,3) from {self.cityName}'''
        return cursor.execute(command).fetchone()[0]

    def get_tuple(self) -> tuple [float,float,float,float,list[float]]: 
        """Returns all the information of the solar system in a format that
        is used by the legacy code"""
        return (self.yearlyProduction,self.maxDischarge,self.maxCharge,
                self.idealBatterySize,self.systemShortFalls)  

    def get_solar_size_coefficient(self) -> float:
        """Gets the solar size cofficient by matching system production with
        given bill"""
        return round(sum(ELECTRIC_BILL) / self.yearlyProduction,2)
    def get_solar_system_size(self) -> float:
        """Returns the solar system size adjusted with the solar coefficient"""
        return self.solarSizeCoefficient


    def process_data(self,noBatterySizes:int):
        """Populate all fields from the Database
        method call order matters"""
        self.yearlyProduction = self.get_yearly_production()
        self.solarSizeCoefficient = self.get_solar_size_coefficient()
        self.solarArraySize = self.get_solar_system_size()

        self.maxCharge,self.maxDischarge = self.get_charge_and_discharge()
        self.idealBatterySize = self.get_ideal_battery_size() 
        self.idealBatterySize *= self.solarSizeCoefficient
        self.systemShortFalls = self.get_shortfalls(noBatterySizes)

class PriceInfo:
    def __init__(self,solarSystem :SolarSystem) -> None:
        # system related costs
        self.solarSystem = solarSystem
        self.solarSizeCoefficient = round(sum(ELECTRIC_BILL) / self.solarSystem.yearlyProduction,2)
        self.batteryCost = BATTERYPRICE * solarSystem.idealBatterySize
        self.panelCost = PANELPRICE * self.solarSizeCoefficient 
        self.overHeadCost  = (self.panelCost + self.batteryCost)* (OVERHEADPRICE/100)
        self.yearlySaving = round(sum(ELECTRIC_BILL)*ELECTRICITYPRICE,1) 
        self.totalSystemCost = round(self.batteryCost + self.panelCost + self.overHeadCost,2)                                                               

        #Return on investment
        self.breakEvenYears = self.totalSystemCost/self.yearlySaving
        self.breakEvenMonths = math.ceil((self.breakEvenYears - math.trunc(self.breakEvenYears)) * 12)
        self.breakEvenYears = math.trunc(self.breakEvenYears)

        batteryLifeSpan = round((MAXBATTERYCYCLES / 365))
        panelLifeSpan = SOLARPANEL_LIFESPAN
        self.systemLifeSpan = 0 
        if batteryLifeSpan > panelLifeSpan:
            self.systemLifeSpan = panelLifeSpan
        else:
            self.systemLifeSpan = batteryLifeSpan
        # earnings in months
        self.totalSaving = round((self.systemLifeSpan*self.yearlySaving)-self.totalSystemCost,2)
        self.returnOnInvestment = round((self.totalSaving/self.totalSystemCost)*100,1)

class Analysis:
    def __init__(self,priceInfo : PriceInfo) -> None:
        self.figure,self.ax = plt.subplots(3,1)
        self.data : tuple = priceInfo.solarSystem.get_tuple()
        self.priceInfo = priceInfo
        self.months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct'
              ,'Nov','Dec']

    def print_general_system_info(self):
        print("Your system size should be",self.priceInfo.solarSizeCoefficient,'kw')
        print("Your battery size should be",self.priceInfo.solarSystem.idealBatterySize,'kwh')
        print("The optimal yearly production of your solar system should be",self.priceInfo.solarSystem.yearlyProduction,"kwh")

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
        self.ax[0].plot([self.data[3]*(x/len(self.data[-1])) for x in range(1,len(self.data[-1])+1)],[(shortfall/self.data[0])*100 for shortfall in self.data[-1]])
        self.ax[0].set_xlabel('Battery Size (kwh)')
        self.ax[0].set_ylabel('Annual shortfall (as % of total)')
        self.ax[0].set_yticks([x for x in range(0,70,10)])    
    def show_system_price_pie_chart(self):
        priceInfo = self.priceInfo
        monthlyProduction = [x*200 for x in range(1,13)]  
        monthlyConsumption = [100 for x in range(12)]  
        production, = self.ax[1].plot(self.months,monthlyProduction)
        consumption, = self.ax[1].plot(self.months,monthlyConsumption)
        self.ax[1].legend([production,consumption],['A','B'])

        #ax[2].pie([panelCost,batteryCost,overHeadCost],labels = ['Panel Cost','Battery Cost','Overhead Cost'],autopct = '%.1f%%')
        self.ax[2].pie([priceInfo.panelCost,priceInfo.batteryCost],labels = ['Panel Cost','Battery Cost'],autopct = '%.1f%%')

    def show_info(self):
        self.plot_battery_size_against_shortfall()
        self.print_general_system_info()
        self.show_system_price_pie_chart()
        plt.show()

if __name__ == '__main__':
    solarsystem = SolarSystem(conn,'multan')
    priceInfo = PriceInfo(solarsystem)
    analysis = Analysis(priceInfo)
    analysis.show_info()
