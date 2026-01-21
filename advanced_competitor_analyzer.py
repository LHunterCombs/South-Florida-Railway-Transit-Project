# advanced_competitor_analyzer.py
#
# Description:
# A robust and configurable script to analyze Brightline's competitors across multiple routes.
# It reads configuration from 'config.json', calculates costs for driving and ride-sharing,
# and reads pre-defined estimates for flights and buses.
# It saves all data to a CSV file for historical analysis.
#
# Author: [Your Name]
#
# How to Run:
# 1. Make sure 'config.json' is in the same directory.
# 2. Edit 'config.json' to define routes, dates, and average competitor prices.
# 3. Run from your terminal: python advanced_competitor_analyzer.py

import json
import csv
from datetime import datetime

def load_config():
    """Loads the analysis configuration from config.json."""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: 'config.json' not found. Please create it.")
        return None
    except json.JSONDecodeError:
        print("Error: 'config.json' is not formatted correctly. Please check for typos.")
        return None

def get_flight_data(route):
    """Reads the average flight data from the route config."""
    print(f"--- [Flights] Reading avg price for {route['origin']} -> {route['destination']} ---")
    if route.get("avg_flight_price") == "N/A":
        return None # No flights for this route
    return {
        "price": route.get("avg_flight_price", "$0.00"),
        "travel_time": route.get("avg_flight_time", "N/A"),
        "notes": "Avg. price from config"
    }

def get_bus_data(route):
    """Reads the average bus data from the route config."""
    print(f"--- [Bus] Reading avg price for {route['origin']} -> {route['destination']} ---")
    if route.get("avg_bus_price") == "N/A":
        return None # No buses for this route
    return {
        "price": route.get("avg_bus_price", "$0.00"),
        "travel_time": route.get("avg_bus_time", "N/A"),
        "notes": "Avg. price from config"
    }

def calculate_driving_cost(route, params):
    """Calculates the estimated cost of driving a personal car."""
    print(f"--- [Car] Calculating cost for {route['origin']} -> {route['destination']} ---")
    dist = route['distance_miles']
    travel_time_hours = (dist / 50.0) + 0.25
    gas_wear_cost = dist * params['irs_mileage_rate']
    toll_key = f"tolls_{route['origin'][:3].lower()}_{route['destination'][:3].lower()}"
    tolls = params.get(toll_key, 0)
    parking_key = f"{route['destination'].lower().replace(' ','_')}_parking_avg"
    parking = params.get(parking_key, 25.0)
    total_cost = gas_wear_cost + tolls + parking
    return {
        "price": f"${total_cost:.2f}",
        "travel_time": f"~{travel_time_hours:.1f} hours",
        "notes": f"Includes ~${parking:.2f} parking"
    }

def calculate_rideshare_cost(route, params):
    """Calculates the estimated cost of an Uber/Lyft."""
    print(f"--- [Rideshare] Calculating cost for {route['origin']} -> {route['destination']} ---")
    dist = route['distance_miles']
    travel_time_min = (dist / 50.0) * 60
    cost = (params['uber_base_fare'] +
            (dist * params['uber_per_mile_rate']) +
            (travel_time_min * params['uber_per_minute_rate']))
    if dist > 50:
        cost *= 1.1
    return {
        "price": f"${cost:.2f}",
        "travel_time": f"~{(travel_time_min / 60):.1f} hours",
        "notes": "Off-peak estimate"
    }

def save_to_csv(data):
    """Saves the collected data to a CSV file."""
    if not data:
        return
    
    fieldnames = data[0].keys()
    file_exists = False
    try:
        with open('competitor_data.csv', 'r') as f:
            if f.read():
                file_exists = True
    except FileNotFoundError:
        pass

    # We use 'w' (write) mode to create a fresh file every time.
    with open('competitor_data.csv', 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print("\n[SUCCESS] Successfully saved all data to 'competitor_data.csv'")

if __name__ == "__main__":
    config = load_config()
    if not config:
        exit()

    all_results = []

    try:
        for travel_date in config['travel_dates']:
            print(f"\n{'='*60}\nAnalyzing competitors for travel date: {travel_date}\n{'='*60}")
            for route in config['routes']:
                origin, dest = route['origin'], route['destination']
                print(f"\n--- Processing route: {origin} to {dest} ---")
                
                flight_data = get_flight_data(route)
                bus_data = get_bus_data(route)
                car_data = calculate_driving_cost(route, config['cost_parameters'])
                rideshare_data = calculate_rideshare_cost(route, config['cost_parameters'])

                for competitor, data in [("Flight", flight_data), ("Bus", bus_data), ("Driving", car_data), ("Rideshare", rideshare_data)]:
                    if data:
                        all_results.append({
                            "scrape_date": datetime.now().strftime('%Y-%m-%d'),
                            "travel_date": travel_date,
                            "origin": origin,
                            "destination": dest,
                            "competitor": competitor,
                            "price": data['price'],
                            "travel_time": data['travel_time'],
                            "notes": data.get('notes', '')
                        })
    finally:
        if all_results:
            save_to_csv(all_results)
        else:
            print("\n[INFO] No data was collected.")