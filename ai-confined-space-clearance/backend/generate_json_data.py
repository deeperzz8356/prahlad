"""
Generate JSON files for manual import into MongoDB Atlas via Compass
"""

import json
from datetime import datetime, timedelta
import random

def generate_sensor_readings(count=100):
    """Generate sensor readings"""
    readings = []
    base_time = datetime.utcnow()
    locations = ['site-001', 'site-002', 'site-003']
    
    for i in range(count):
        timestamp = base_time - timedelta(minutes=i * 2)
        location = random.choice(locations)
        
        is_alert = random.random() < 0.15
        
        if is_alert:
            methane = random.uniform(8000, 20000)
            h2s = random.uniform(100, 250)
            oxygen = random.uniform(17, 19)
        else:
            methane = random.uniform(800, 4000)
            h2s = random.uniform(10, 80)
            oxygen = random.uniform(19.5, 21.5)
        
        reading = {
            'timestamp': {'$date': timestamp.isoformat() + 'Z'},
            'location_id': location,
            'methane_ppm': round(methane, 2),
            'hydrogen_sulfide_ppm': round(h2s, 2),
            'carbon_monoxide_ppm': round(random.uniform(0, 5), 2),
            'oxygen_percent': round(oxygen, 2),
            'temperature_celsius': round(random.uniform(15, 30), 2),
            'humidity_percent': round(random.uniform(30, 90), 2),
            'pressure_hpa': round(random.uniform(990, 1030), 2),
            'water_level_cm': round(random.uniform(0, 50), 2),
            'device_id': f"sensor-{random.randint(1, 10):02d}",
            'signal_strength': random.randint(40, 100),
            'battery_level': random.randint(20, 100),
        }
        readings.append(reading)
    
    return readings

def generate_risk_assessments(readings):
    """Generate risk assessments"""
    assessments = []
    
    for reading in readings:
        methane = reading['methane_ppm']
        h2s = reading['hydrogen_sulfide_ppm']
        oxygen = reading['oxygen_percent']
        
        methane_risk = min(100, (methane / 15000) * 100)
        h2s_risk = min(100, (h2s / 250) * 100)
        oxygen_risk = 50 if (oxygen < 19.5 or oxygen > 23.5) else 0
        
        risk_score = int(methane_risk * 0.35 + h2s_risk * 0.35 + oxygen_risk * 0.30)
        
        if risk_score <= 30:
            decision = 'ALLOWED'
            status = 'SAFE'
        elif risk_score <= 70:
            decision = 'CAUTION'
            status = 'WARNING'
        else:
            decision = 'DENIED'
            status = 'CRITICAL'
        
        assessment = {
            'timestamp': reading['timestamp'],
            'location_id': reading['location_id'],
            'risk_score': risk_score,
            'entry_decision': decision,
            'risk_level': status,
            'confidence': round(random.uniform(0.85, 0.99), 3),
            'sensor_reading': {
                'methane_ppm': methane,
                'hydrogen_sulfide_ppm': h2s,
                'oxygen_percent': oxygen,
            },
        }
        assessments.append(assessment)
    
    return assessments

def generate_emergency_events():
    """Generate emergency events"""
    base_time = datetime.utcnow()
    
    return [
        {
            'timestamp': {'$date': (base_time - timedelta(hours=5)).isoformat() + 'Z'},
            'location_id': 'site-001',
            'event_type': 'HIGH_METHANE_DETECTION',
            'severity': 'CRITICAL',
            'message': 'Methane exceeded safe limits',
            'status': 'RESOLVED',
        },
        {
            'timestamp': {'$date': (base_time - timedelta(hours=3)).isoformat() + 'Z'},
            'location_id': 'site-002',
            'event_type': 'LOW_OXYGEN',
            'severity': 'CRITICAL',
            'message': 'Oxygen below 19.5%',
            'status': 'RESOLVED',
        },
        {
            'timestamp': {'$date': (base_time - timedelta(hours=1)).isoformat() + 'Z'},
            'location_id': 'site-003',
            'event_type': 'HIGH_H2S_DETECTION',
            'severity': 'CRITICAL',
            'message': 'H2S exceeded safe limits',
            'status': 'RESOLVED',
        },
    ]

if __name__ == "__main__":
    print("Generating JSON data files...")
    
    # Generate data
    readings = generate_sensor_readings(100)
    assessments = generate_risk_assessments(readings)
    events = generate_emergency_events()
    
    # Write to files
    with open('sensorreadings.json', 'w') as f:
        json.dump(readings, f, indent=2)
    print(f"✅ Created sensorreadings.json ({len(readings)} documents)")
    
    with open('riskassessments.json', 'w') as f:
        json.dump(assessments, f, indent=2)
    print(f"✅ Created riskassessments.json ({len(assessments)} documents)")
    
    with open('emergencyevents.json', 'w') as f:
        json.dump(events, f, indent=2)
    print(f"✅ Created emergencyevents.json ({len(events)} documents)")
    
    print("\n📋 Next steps:")
    print("1. Download MongoDB Compass: https://www.mongodb.com/try/download/compass")
    print("2. Connect using: mongodb+srv://user1:XKOxyb7nPMbGdo1z@robo.5mi2dp3.mongodb.net/?appName=robo")
    print("3. Select 'confined-space' database")
    print("4. For each collection:")
    print("   - Click 'ADD DATA' → 'Import JSON'")
    print("   - Select the corresponding .json file")
    print("   - Click 'Import'")
    print("\n✨ Done! Your dashboard will show real data.")
