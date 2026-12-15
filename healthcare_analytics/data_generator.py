import sqlite3
import random
from datetime import datetime, timedelta

def create_database(db_name="healthcare.db"):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # Create Patients Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            patient_id INTEGER PRIMARY KEY,
            age INTEGER,
            gender TEXT
        )
    ''')

    # Create Admissions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admissions (
            admission_id INTEGER PRIMARY KEY,
            patient_id INTEGER,
            admission_date DATE,
            discharge_date DATE,
            diagnosis TEXT,
            department TEXT,
            treatment_cost REAL,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        )
    ''')

    conn.commit()
    return conn

def generate_data(conn, num_patients=1000, num_admissions=1500):
    cursor = conn.cursor()
    
    # Generate Patients
    genders = ['Male', 'Female']
    patients_data = []
    for i in range(1, num_patients + 1):
        age = int(random.gauss(55, 20)) # Mean 55, SD 20
        age = max(1, min(100, age)) # Clamp between 1 and 100
        gender = random.choice(genders)
        patients_data.append((i, age, gender))
        
    cursor.executemany('INSERT OR IGNORE INTO patients VALUES (?, ?, ?)', patients_data)

    # Generate Admissions
    diagnoses_departments = {
        'Cardiology': ['Heart Attack', 'Arrhythmia', 'Heart Failure'],
        'Neurology': ['Stroke', 'Migraine', 'Epilepsy'],
        'Orthopedics': ['Fracture', 'Joint Replacement', 'Arthritis'],
        'Oncology': ['Chemotherapy', 'Radiation Therapy', 'Tumor Removal'],
        'General Surgery': ['Appendicitis', 'Hernia', 'Gallbladder Removal'],
        'Emergency': ['Trauma', 'Poisoning', 'Severe Allergic Reaction']
    }
    
    departments = list(diagnoses_departments.keys())
    
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2023, 12, 31)
    date_range = (end_date - start_date).days

    admissions_data = []
    for i in range(1, num_admissions + 1):
        patient_id = random.randint(1, num_patients)
        
        # Random admission date
        days_offset = random.randint(0, date_range)
        admission_date = start_date + timedelta(days=days_offset)
        
        # Random length of stay (1 to 21 days)
        los = int(random.expovariate(1/4)) + 1 # Exponential distribution, mean ~4 days
        los = min(los, 45) # Cap at 45 days
        discharge_date = admission_date + timedelta(days=los)
        
        department = random.choice(departments)
        diagnosis = random.choice(diagnoses_departments[department])
        
        # Cost generation based on department
        base_cost = random.uniform(500, 2000)
        if department == 'Cardiology' or department == 'Oncology':
            base_cost *= 3
        elif department == 'Neurology' or department == 'Orthopedics':
            base_cost *= 2
            
        treatment_cost = round(base_cost + (los * random.uniform(100, 500)), 2)
        
        admissions_data.append((
            i, 
            patient_id, 
            admission_date.strftime('%Y-%m-%d'), 
            discharge_date.strftime('%Y-%m-%d'), 
            diagnosis, 
            department, 
            treatment_cost
        ))

    cursor.executemany('INSERT OR IGNORE INTO admissions VALUES (?, ?, ?, ?, ?, ?, ?)', admissions_data)
    
    conn.commit()
    print(f"Successfully generated {num_patients} patients and {num_admissions} admissions.")

if __name__ == "__main__":
    db_name = "healthcare.db"
    print(f"Creating database {db_name} and generating synthetic data...")
    conn = create_database(db_name)
    
    # Clear existing data if running multiple times
    conn.execute("DELETE FROM admissions")
    conn.execute("DELETE FROM patients")
    
    generate_data(conn)
    conn.close()
    print("Data generation complete.")
