import sqlite3

def init_db():
    conn = sqlite3.connect("apts.db")
    cursor = conn.cursor()
    
    # Reiniciar tabla
    cursor.execute("DROP TABLE IF EXISTS apts")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS apts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            origin TEXT,
            targets TEXT,
            description TEXT,
            lat REAL,
            lon REAL
        )
    """)

    # DATOS DE 50 APTs REALES
    apts = [
        # RUSSIA (Moscow: 55.75, 37.61)
        ("APT28 (Fancy Bear)", "Russia", "Gov, Military, NATO", "GRU-linked group known for DNC hack and attacks on elections.", 55.75, 37.61),
        ("APT29 (Cozy Bear)", "Russia", "Gov, Think Tanks, Tech", "SVR-linked, stealthy, behind SolarWinds compromise.", 55.75, 37.61),
        ("Turla (Venomous Bear)", "Russia", "Gov, Military, Diplo", "Advanced group using satellite exfiltration techniques.", 55.75, 37.61),
        ("Sandworm (Voodoo Bear)", "Russia", "Energy, Ukraine", "Destructive attacks like BlackEnergy and NotPetya.", 55.75, 37.61),
        ("Gamaredon", "Russia", "Ukraine Gov/Military", "FSB-linked, high volume operations against Ukraine.", 55.75, 37.61),
        ("Dragonfly (Energetic Bear)", "Russia", "Energy, Critical Infra", "Focuses on sabotage and espionage in energy sector.", 55.75, 37.61),
        ("Silence", "Russia", "Financial, Banks", "Cybercriminal group targeting financial institutions.", 55.75, 37.61),
        ("Wizard Spider", "Russia", "Financial, Big Game", "TrickBot and Conti ransomware operators.", 55.75, 37.61),

        # CHINA (Beijing: 39.90, 116.40)
        ("APT41 (Double Dragon)", "China", "Gaming, Tech, Health", "Dual espionage and cybercrime operations.", 39.90, 116.40),
        ("APT27 (Emissary Panda)", "China", "Aerospace, Gov", "Uses custom malware like HiRAT against defense bases.", 39.90, 116.40),
        ("APT40 (Krypton Panda)", "China", "Maritime, Engineering", "Naval espionage supporting Belt and Road Initiative.", 39.90, 116.40),
        ("APT10 (Stone Panda)", "China", "MSP, Tech, Japan", "Cloud Hopper campaign targeting service providers.", 39.90, 116.40),
        ("APT31 (Zirconium)", "China", "Gov, Political", "Focus on intellectual property and political intel.", 39.90, 116.40),
        ("Mustang Panda", "China", "NGOs, SE Asia", "Targets NGOs and religious groups using USB worms.", 39.90, 116.40),
        ("Hafnium", "China", "Exchange Servers, US", "Exploited zero-days in MS Exchange servers.", 39.90, 116.40),
        ("Deep Panda", "China", "US Gov, Defense", "Attributed to OPM data breach.", 39.90, 116.40),
        ("Wicked Panda", "China", "Pharma, Tech", "Involved in COVID-19 research theft attempts.", 39.90, 116.40),
        ("Gothic Panda", "China", "Defense, Aero", "Historical targeting of US defense contractors.", 39.90, 116.40),

        # NORTH KOREA (Pyongyang: 39.03, 125.76)
        ("Lazarus Group", "North Korea", "Banks, Crypto, Sony", "Responsible for WannaCry and Sony Pictures hack.", 39.03, 125.76),
        ("APT37 (Reaper)", "North Korea", "South Korea, Japan", "Focuses on defectors and unification ministry.", 39.03, 125.76),
        ("Kimsuky", "North Korea", "Nuclear, Diplomacy", "Social engineering against policy experts.", 39.03, 125.76),
        ("Andariel", "North Korea", "Defense, ATM", "Sub-group of Lazarus targeting South Korean defense.", 39.03, 125.76),
        ("BlueNoroff", "North Korea", "SWIFT, Banks", "Financial theft wing of Lazarus group.", 39.03, 125.76),

        # IRAN (Tehran: 35.68, 51.38)
        ("APT33 (Elfin)", "Iran", "Aero, Energy", "Known for Shamoon wiper malware.", 35.68, 51.38),
        ("APT34 (OilRig)", "Iran", "Middle East Gov", "Social engineering via LinkedIn.", 35.68, 51.38),
        ("MuddyWater", "Iran", "Telco, Gov", "Espionage group targeting Middle East neighbors.", 35.68, 51.38),
        ("Charming Kitten", "Iran", "Journalists, Rights", "Targets dissidents and academics.", 35.68, 51.38),
        ("Fox Kitten", "Iran", "VPN, Enterprise", "Provides access to other APTs.", 35.68, 51.38),
        ("Lyceum", "Iran", "Energy, Telecom", "Targeting strategic sectors in Africa and Middle East.", 35.68, 51.38),

        # VIETNAM (Hanoi: 21.02, 105.83)
        ("APT32 (OceanLotus)", "Vietnam", "Auto, Manufacturing", "Targets foreign investors and dissidents in Vietnam.", 21.02, 105.83),

        # INDIA (New Delhi: 28.61, 77.20)
        ("APT-C-35 (Patchwork)", "India", "Pakistan, China", "Copy-paste code, targets military relations.", 28.61, 77.20),
        ("SideWinder", "India", "Pakistan Military", "High volume phishing campaigns.", 28.61, 77.20),
        ("Bitter", "India", "China, Pakistan", "Espionage focused on border tensions.", 28.61, 77.20),

        # PAKISTAN (Islamabad: 33.68, 73.04)
        ("APT36 (Transparent Tribe)", "Pakistan", "Indian Army", "Uses Honey Traps and Android malware.", 33.68, 73.04),
        ("Gorgon Group", "Pakistan", "Gov, Crypto", "Mixed espionage and crime operations.", 33.68, 73.04),

        # USA (Washington DC: 38.90, -77.03)
        ("Equation Group", "USA", "Global, Telecom", "Linked to NSA TAO, incredibly advanced toolkit.", 38.90, -77.03),
        ("Longhorn", "USA", "Intel, Gov", "Attributed to CIA tools (Vault7).", 38.90, -77.03),

        # ISRAEL (Tel Aviv: 32.08, 34.78)
        ("Unit 8200", "Israel", "Middle East", "SIGINT unit, credited with Stuxnet involvement.", 32.08, 34.78),
        ("BlackCube", "Israel", "Corporate", "Private intelligence agency for hire.", 32.08, 34.78),

        # OTHERS
        ("Dark Caracal", "Lebanon", "Mobile, Gov", "Operated from GDGS building, massive mobile surveillance.", 33.89, 35.50),
        ("SandCat", "Uzbekistan", "Human Rights", "NSS linked, tests Kaspersky AV on themselves.", 41.29, 69.24),
        ("Promethium (StrongPity)", "Turkey", "Users", "Uses watering hole attacks with trojanized software.", 39.93, 32.85),
        ("Machete", "Venezuela", "Military", "Cyber espionage in Latin America.", 10.48, -66.90),
        ("Careto (The Mask)", "Spain", "Gov, Energy", "Highly advanced, Spanish-speaking malware (dormant).", 40.41, -3.70),
        ("Animal Farm", "France", "Syria, Iran", "Linked to French intelligence (DGSE).", 48.85, 2.35),
        ("Regin", "United Kingdom", "EU, Belagcom", "GCHQ/NSA linked complex spying platform.", 51.50, -0.12),
        ("Ghostwriter", "Belarus", "NATO, Poland", "Disinformation campaigns and credential theft.", 53.90, 27.56),
        ("Red October", "Russia", "Diplomatic", "Old but famous massive cyber-espionage campaign.", 55.75, 37.61),
        ("DarkHotel", "South Korea", "Executives", "Targets CEOs via hotel WiFi networks.", 37.56, 126.97)
    ]

    cursor.executemany("INSERT INTO apts (name, origin, targets, description, lat, lon) VALUES (?, ?, ?, ?, ?, ?)", apts)
    conn.commit()
    conn.close()
    print(f"✅ Base de datos poblada con éxito: {len(apts)} grupos insertados.")

if __name__ == "__main__":
    init_db()
