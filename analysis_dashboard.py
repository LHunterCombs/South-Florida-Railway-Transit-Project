# analysis_dashboard.py
#
# Description:
# This script reads 'competitor_data.csv', processes the data,
# and generates a fully interactive HTML dashboard ('dashboard.html')
# for scenario analysis, now including REVENUE MODELING.
#
# Author: [Your Name]
#
# How to Run:
# 1. First, run 'advanced_competitor_analyzer.py' to create/update your data.
# 2. Make sure you have pandas and jinja2:
#    pip install pandas jinja2
# 3. Run this script from your terminal: python analysis_dashboard.py
# 4. Open the generated 'dashboard.html' file in your browser.

import pandas as pd
import json
from jinja2 import Environment, FileSystemLoader, select_autoescape
import os
from datetime import datetime

# --- Configuration ---
CSV_FILE = 'competitor_data.csv'
CONFIG_FILE = 'config.json' # <-- Need to read config for volume
HTML_OUTPUT_NAME = 'dashboard.html'
# ---------------------

# --- THIS IS THE FIX ---
# Added the missing load_config function
def load_config():
    """Loads the analysis configuration from config.json."""
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: '{CONFIG_FILE}' not found. Please create it.")
        return None
    except json.JSONDecodeError:
        print(f"Error: '{CONFIG_FILE}' is not formatted correctly. Please check for typos.")
        return None
# --- END OF FIX ---

def load_and_clean_data(csv_file, config):
    """Loads the CSV, cleans price data, and merges with config data."""
    try:
        df = pd.read_csv(csv_file)
    except FileNotFoundError:
        print(f"Error: '{csv_file}' not found.")
        print("Please run 'advanced_competitor_analyzer.py' first to create the data file.")
        return None
    
    # Clean the 'price' column (e.g., "$129.00" -> 129.0)
    df['price_cleaned'] = df['price'].astype(str).str.replace(r'[^\d.]', '', regex=True)
    df['price_cleaned'] = pd.to_numeric(df['price_cleaned'], errors='coerce')
    
    # Create a unique route string for the dropdown
    df['route_str'] = df['origin'] + ' to ' + df['destination']
    
    # --- NEW: Merge Volume Data from Config ---
    route_volumes = {route['origin'] + ' to ' + route['destination']: route['base_daily_volume'] for route in config['routes']}
    date_multipliers = {date['date']: date['projected_demand_multiplier'] for date in config['travel_dates']}
    
    df['base_volume'] = df['route_str'].map(route_volumes)
    df['demand_multiplier'] = df['travel_date'].map(date_multipliers)
    df['projected_volume'] = df['base_volume'] * df['demand_multiplier']
    # --- End New Section ---

    print(f"Successfully loaded and cleaned {len(df)} data entries.")
    return df

def create_dashboard_html(df, config):
    """Generates the interactive HTML dashboard file."""
    if df is None:
        return

    # Prepare data for JavaScript: Convert DataFrame to a JSON object
    data_for_js = {}
    for date in df['travel_date'].unique():
        date_df = df[df['travel_date'] == date]
        date_data = {}
        for route in date_df['route_str'].unique():
            route_df = date_df[date_df['route_str'] == route]
            date_data[route] = route_df.to_dict('records')
        data_for_js[date] = date_data

    # Get unique lists for dropdowns
    travel_dates = sorted(df['travel_date'].unique().tolist())
    routes = sorted(df['route_str'].unique().tolist())
    
    # Get date labels for the dropdown
    date_labels = {date['date']: date['label'] for date in config['travel_dates']}

    html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Brightline Competitor Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: 'Inter', sans-serif; }
        /* Simple toggle switch styles */
        .switch { position: relative; display: inline-block; width: 50px; height: 24px; }
        .switch input { opacity: 0; width: 0; height: 0; }
        .slider { position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0; background-color: #ccc; transition: .4s; border-radius: 34px; }
        .slider:before { position: absolute; content: ""; height: 16px; width: 16px; left: 4px; bottom: 4px; background-color: white; transition: .4s; border-radius: 50%; }
        input:checked + .slider { background-color: #00a0e1; }
        input:checked + .slider:before { transform: translateX(26px); }
        .chart-container { height: 300px; }
    </style>
</head>
<body class="bg-gray-100 p-8">
    <div class="max-w-7xl mx-auto bg-white rounded-lg shadow-xl p-8">
        
        <div class="flex justify-between items-center mb-6">
            <h1 class="text-3xl font-bold text-gray-800">Brightline Competitor Dashboard</h1>
            <div class="text-sm text-gray-500">Data Scraped: {{ scrape_date }}</div>
        </div>

        <!-- Filters -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <div>
                <label for="travel-date-select" class="block text-sm font-medium text-gray-700">Select Travel Date</label>
                <select id="travel-date-select" class="mt-1 block w-full p-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500">
                    {% for date in travel_dates %}
                        <option value="{{ date }}">{{ date }} ({{ date_labels[date] }})</option>
                    {% endfor %}
                </select>
            </div>
            <div>
                <label for="route-select" class="block text-sm font-medium text-gray-700">Select Route</label>
                <select id="route-select" class="mt-1 block w-full p-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500">
                    {% for route in routes %}
                        <option value="{{ route }}">{{ route }}</option>
                    {% endfor %}
                </select>
            </div>
        </div>

        <!-- Scenario Modeling -->
        <div class="bg-gray-50 p-6 rounded-lg mb-8">
            <h2 class="text-xl font-semibold text-gray-700 mb-4">Run "What-If" Scenario</h2>
            <div class="flex flex-col md:flex-row md:items-center justify-between">
                <div class="flex-1 mb-4 md:mb-0 md:mr-6">
                    <label for="brightline-price" class="block text-sm font-medium text-gray-700">Brightline Ticket Price: <span id="brightline-price-label" class="font-bold text-blue-600">$79</span></label>
                    <input id="brightline-price" type="range" min="19" max="299" value="79" class="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer">
                </div>
                <div class="flex items-center">
                    <label for="include-travel-time" class="mr-3 text-sm font-medium text-gray-700">Include Total Travel Time?</label>
                    <label class="switch">
                        <input type="checkbox" id="include-travel-time">
                        <span class="slider"></span>
                    </label>
                </div>
            </div>
        </div>

        <!-- Dashboard Output -->
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <!-- Chart -->
            <div class="bg-white p-6 rounded-lg shadow">
                <h3 class="text-lg font-semibold text-gray-700 mb-4">Price Comparison</h3>
                <div class="chart-container">
                    <canvas id="competitorChart"></canvas>
                </div>
            </div>
            <!-- Insights Table -->
            <div class="bg-white p-6 rounded-lg shadow">
                <h3 class="text-lg font-semibold text-gray-700 mb-4">Data Breakdown</h3>
                <div class="overflow-x-auto">
                    <table class="min-w-full divide-y divide-gray-200">
                        <thead class="bg-gray-50">
                            <tr>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Competitor</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Price</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Travel Time</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Notes</th>
                            </tr>
                        </thead>
                        <tbody id="insights-table" class="bg-white divide-y divide-gray-200">
                            <!-- JS will populate this -->
                        </tbody>
                    </table>
                </div>
            </div>
            <!-- NEW: Revenue Chart -->
            <div class="bg-white p-6 rounded-lg shadow lg:col-span-2">
                <h3 class="text-lg font-semibold text-gray-700 mb-4">"What-If" Revenue Model</h3>
                <div class="mb-4">
                    <p class="text-sm text-gray-600">Projected Market Volume for <span id="volume-date" class="font-bold"></span> on <span id="volume-route" class="font-bold"></span>: <span id="volume-total" class="font-bold text-lg text-blue-600">0</span> passengers</p>
                </div>
                <div class="chart-container" style="height: 350px;">
                    <canvas id="revenueChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script>
        // --- 1. Get Data from Python ---
        const allData = {{ data_for_js | tojson }};
        const brightlineBaseTime = 3.0; // Base 3-hour travel time for Brightline
        const brightlineShortHaulTime = 0.75; // 45 min for short routes
        const valueOfTime = 25; // $25/hr value of time

        // --- 2. Get HTML Elements ---
        const dateSelect = document.getElementById('travel-date-select');
        const routeSelect = document.getElementById('route-select');
        const priceSlider = document.getElementById('brightline-price');
        const priceLabel = document.getElementById('brightline-price-label');
        const timeToggle = document.getElementById('include-travel-time');
        const tableBody = document.getElementById('insights-table');
        const volumeDate = document.getElementById('volume-date');
        const volumeRoute = document.getElementById('volume-route');
        const volumeTotal = document.getElementById('volume-total');
        
        // --- 3. Chart Setup ---
        const ctxPrice = document.getElementById('competitorChart').getContext('2d');
        let priceChart = new Chart(ctxPrice, {
            type: 'bar',
            data: { labels: [], datasets: [{ label: 'Cost (USD)', data: [], backgroundColor: ['#00a0e1', '#00b140', '#f37021', '#fa0019', '#ffc000'] }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => `$${ctx.parsed.y.toFixed(2)}` } } }, scales: { y: { beginAtZero: true, ticks: { callback: (val) => '$' + val } } } }
        });

        const ctxRevenue = document.getElementById('revenueChart').getContext('2d');
        let revenueChart = new Chart(ctxRevenue, {
            type: 'bar',
            data: { labels: [], datasets: [{ label: 'Projected Revenue (USD)', data: [], backgroundColor: ['#00a0e1', '#00b140', '#f37021', '#fa0019', '#ffc000'] }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => `$${ctx.parsed.y.toFixed(0)}` } } }, scales: { y: { beginAtZero: true, ticks: { callback: (val) => '$' + val } } } }
        });

        // --- 4. Main Update Function ---
        function updateDashboard() {
            const selectedDate = dateSelect.value;
            const selectedRoute = routeSelect.value;
            const brightlinePrice = parseFloat(priceSlider.value);
            const includeTime = timeToggle.checked;
            
            const routeData = allData[selectedDate][selectedRoute];
            const marketVolume = routeData[0].projected_volume; // Get volume from first item
            
            let priceLabels = [];
            let priceData = [];
            let revenueLabels = [];
            let revenueData = [];
            let tableHtml = '';

            // Add Brightline Scenario Data
            const isLongHaul = selectedRoute.includes('Orlando');
            const brightlineTime = isLongHaul ? brightlineBaseTime : brightlineShortHaulTime;
            const brightlineValue = includeTime ? (brightlinePrice + (brightlineTime * valueOfTime)) : brightlinePrice;
            
            priceLabels.push('Brightline (Scenario)');
            priceData.push(brightlineValue);
            
            tableHtml += `
                <tr class="bg-blue-50">
                    <td class="px-4 py-3 font-bold text-blue-600">Brightline (Scenario)</td>
                    <td class="px-4 py-3 font-bold text-blue-600">$${brightlinePrice.toFixed(2)}</td>
                    <td class="px-4 py-3 font-medium">~${brightlineTime.toFixed(1)} hours</td>
                    <td class="px-4 py-3 text-sm">Your "What-If" price</td>
                </tr>
            `;

            // Prep for Revenue Model
            let competitorValues = [];
            
            // Add Competitor Data
            routeData.forEach(item => {
                priceLabels.push(item.competitor);
                revenueLabels.push(item.competitor);
                
                let price = item.price_cleaned;
                let time = parseFloat(item.travel_time.replace('~', '').split(' ')[0]) || 0;
                
                let value = includeTime ? (price + (time * valueOfTime)) : price;
                competitorValues.push({ name: item.competitor, value: value });
                
                priceData.push(value);
                
                tableHtml += `
                    <tr>
                        <td class="px-4 py-3 font-medium">${item.competitor}</td>
                        <td class="px-4 py-3">${item.price}</td>
                        <td class="px-4 py-3">${item.travel_time}</td>
                        <td class="px-4 py-3 text-sm">${item.notes}</td>
                    </tr>
                `;
            });

            // --- NEW: Revenue Calculation (Simple "Share of Wallet" Model) ---
            let totalValue = brightlineValue;
            competitorValues.forEach(c => { totalValue += c.value; });
            
            // Brightline's "value-based" market share (lower value = higher share)
            const brightlineShare = (1 - (brightlineValue / totalValue)) / (competitorValues.length);
            const brightlineRevenue = marketVolume * brightlineShare * brightlinePrice;
            
            revenueLabels.unshift('Brightline (Scenario)');
            revenueData.unshift(brightlineRevenue);
            
            competitorValues.forEach(c => {
                let share = (1 - (c.value / totalValue)) / (competitorValues.length);
                let price = routeData.find(item => item.competitor === c.name).price_cleaned;
                let revenue = marketVolume * share * price;
                revenueData.push(revenue);
            });
            // --- End Revenue Calculation ---
            
            // Update Price Chart
            priceChart.data.labels = priceLabels;
            priceChart.data.datasets[0].data = priceData;
            priceChart.options.plugins.title = {
                display: true,
                text: includeTime ? 'Total Value Comparison (Price + Value of Time)' : 'Direct Price Comparison',
                font: { size: 16 }
            };
            priceChart.update();
            
            // Update Revenue Chart
            revenueChart.data.labels = revenueLabels;
            revenueChart.data.datasets[0].data = revenueData;
            revenueChart.options.plugins.title = {
                display: true,
                text: 'Projected Revenue (Based on Price & Time Value)',
                font: { size: 16 }
            };
            revenueChart.update();

            // Update Table
            tableBody.innerHTML = tableHtml;
            
            // Update Slider Label
            priceLabel.textContent = '$' + brightlinePrice;
            
            // Update Volume Info
            volumeDate.textContent = dateSelect.options[dateSelect.selectedIndex].text;
            volumeRoute.textContent = selectedRoute;
            volumeTotal.textContent = marketVolume.toLocaleString();
        }

        // --- 5. Event Listeners ---
        dateSelect.addEventListener('change', updateDashboard);
        routeSelect.addEventListener('change', updateDashboard);
        priceSlider.addEventListener('input', updateDashboard);
        timeToggle.addEventListener('change', updateDashboard);

        // --- 6. Initial Load ---
        updateDashboard();
        
    </script>
</body>
</html>
    """

    # --- Write the HTML file ---
    try:
        env = Environment(loader=FileSystemLoader('.'), autoescape=select_autoescape(['html']))
        template = env.from_string(html_template)
        
        html_content = template.render(
            data_for_js=data_for_js,
            travel_dates=travel_dates,
            routes=routes,
            date_labels=date_labels,
            scrape_date=datetime.now().strftime('%Y-%m-%d')
        )
        
        with open(HTML_OUTPUT_NAME, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        print(f"\n[SUCCESS] Successfully generated dashboard!")
        print(f" -> Your actionable tool is ready: '{HTML_OUTPUT_NAME}'")

    except Exception as e:
        print(f"\n[ERROR] Could not generate HTML dashboard: {e}")
        print("Please ensure 'jinja2' is installed: pip install jinja2")

if __name__ == "__main__":
    config = load_config()
    if config:
        df = load_and_clean_data(CSV_FILE, config)
        if df is not None:
            create_dashboard_html(df, config)