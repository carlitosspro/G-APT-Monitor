import sqlite3
import os

DB_NAME = "apts.db"

def setup_database():
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
        print(f"Removed existing {DB_NAME}")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Create table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            origin TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            targets TEXT NOT NULL,
            tactics TEXT NOT NULL
        )
    ''') 
    
    # OSINT Data
    # Coordinates are approximate to the capital cities
    apt_data = [
        (
            "Lazarus Group",
            "North Korea",
            39.0392, 125.7625, # Pyongyang
            "Banks, Cryptocurrency Exchanges, Critical Infrastructure, Defectors",
            "Spear-phishing, Zero-day exploits, Custom Malware (Manuscrypt), Social Engineering"
        ),
        (
            "APT29 (Cozy Bear)",
            "Russia",
            55.7558, 37.6173, # Moscow
            "Government, Diplomatic Organizations, Think Tanks, Healthcare/Vaccine Research",
            "Spear-phishing, Supply Chain Attacks (SolarWinds), Custom Backdoors, Cloud Exploitation"
        ),
        (
            "Sandworm",
            "Russia",
            55.7558, 37.6173, # Moscow (Same as APT29 for origin purposes)
            "Ukraine Critical Infrastructure, Energy Sector, ICS/SCADA systems",
            "Destructive Malware (Wipers), Living-off-the-land, Exploiting Edge Devices"
        ),
        (
            "APT41",
            "China",
            39.9042, 116.4074, # Beijing
            "Technology, Telecom, Healthcare, Video Game Industry",
            "Supply Chain Compromise, Software Vulnerabilities, Dual Espionage/Financial Crime"
        ),
        (
            "Charming Kitten",
            "Iran",
            35.6892, 51.3890, # Tehran
            "Human Rights Activists, Media, Academic Researchers, Dissidents",
            "Elaborate Social Engineering, Impersonation, Spear-phishing, Credential Harvesting"
        )
    ]

    cursor.executemany('''
        INSERT INTO apts (name, origin, lat, lon, targets, tactics)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', apt_data)

    conn.commit()
    print(f"Database {DB_NAME} created successfully with {len(apt_data)} entries.")
    
    # Verify
    cursor.execute("SELECT * FROM apts")
    rows = cursor.fetchall()
    for row in rows:
        print(f"Added: {row[1]} ({row[2]})")

    conn.close()

if __name__ == "__main__":
    setup_database()
