# generate_and_load_sample_policies.py
import mysql.connector
from mysql.connector import Error
import os

# ────────────────────────────────────────────────
# Database configuration (same as your db.py / config.py)
# ────────────────────────────────────────────────
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "Rajeevsonu@2005"),  # ← CHANGE THIS or use env var
    "database": os.getenv("MYSQL_DATABASE", "samvaan_db")
}

# ────────────────────────────────────────────────
# Sample Policies – realistic Telangana / Central schemes
# ────────────────────────────────────────────────
sample_policies = [
    {
        "policy_name": "Rythu Bandhu Scheme",
        "policy_text": "Rythu Bandhu is a direct investment support scheme of the Government of Telangana where financial support is provided to all land-owning farmers at the rate of ₹10,000 per acre per year in two equal installments for kharif and rabi seasons.",
        "summary": "Financial assistance of ₹10,000 per acre per year to farmers.",
        "eligibility": "All land-owning farmers in Telangana (individual or joint pattadar). Excludes tenant farmers and institutional landholders.",
        "required_documents": "Pattadar Passbook, Aadhaar card, Bank account details, Land records"
    },
    {
        "policy_name": "Aasara Pensions",
        "policy_text": "The Aasara Pension scheme provides monthly financial assistance to old age persons, widows, weavers, toddy tappers, disabled persons, beedi workers, single women, and HIV/AIDS patients in Telangana.",
        "summary": "Monthly pension of ₹2,016 to vulnerable groups.",
        "eligibility": "Age 65+ for old age, widows without income, disabled with ≥40% disability, etc. Income limits apply.",
        "required_documents": "Aadhaar, Age proof, Disability certificate (if applicable), Bank passbook, Income certificate"
    },
    {
        "policy_name": "KCR Kit (Amma Vodi)",
        "policy_text": "Under the KCR Kit scheme, pregnant and lactating women receive financial assistance, nutritious food kits, medicines, and baby products during pregnancy and post-delivery.",
        "summary": "Support kit + ₹12,000 financial aid for pregnant women.",
        "eligibility": "Pregnant women from poor households registered under the scheme.",
        "required_documents": "Aadhaar, Pregnancy registration certificate, Bank account"
    },
    {
        "policy_name": "PM Awas Yojana – Gramin (PMAY-G)",
        "policy_text": "Central scheme implemented in Telangana to provide pucca houses with basic amenities to houseless households and those living in kutcha or dilapidated houses in rural areas.",
        "summary": "₹1.20–1.30 lakh assistance for construction of house.",
        "eligibility": "Rural households without pucca house, priority to SC/ST/minorities/women-headed households.",
        "required_documents": "Aadhaar, Ration card, Bank details, Land ownership proof"
    },
    {
        "policy_name": "Telangana Dalit Bandhu",
        "policy_text": "A flagship scheme providing ₹10 lakh financial assistance to each Scheduled Caste family to start their own business or enterprise.",
        "summary": "₹10 lakh one-time grant to SC families for entrepreneurship.",
        "eligibility": "Scheduled Caste families in Telangana (one per family).",
        "required_documents": "Caste certificate, Aadhaar, Bank account, Business plan (simple)"
    },
    {
        "policy_name": "Free Electricity for Agriculture",
        "policy_text": "Telangana Government provides free electricity up to 7 HP for agricultural pump sets to support farming activities.",
        "summary": "Free power supply for agricultural pumps up to 7 HP.",
        "eligibility": "Farmers with agricultural connections in Telangana.",
        "required_documents": "Aadhaar, Pattadar Passbook, Electricity bill copy, Land records"
    },
    {
        "policy_name": "Kalyan Lakshmi / Shaadi Mubarak",
        "policy_text": "Financial assistance of ₹1,00,116 given to brides belonging to SC/ST/Minorities/EBC at the time of marriage to support girl child education and marriage.",
        "summary": "₹1 lakh financial help for marriage of girls from eligible communities.",
        "eligibility": "Girls from SC/ST/BC/Minority/EBC families, age 18+, family income < ₹2 lakh.",
        "required_documents": "Aadhaar, Caste/Income certificate, Marriage certificate, Bank details"
    },
    {
        "policy_name": "Pattana Pragathi",
        "policy_text": "A cleanliness and greenery initiative in urban areas of Telangana to make cities clean, green, and self-sustainable.",
        "summary": "Urban cleanliness, tree plantation and waste management drive.",
        "eligibility": "Municipal wards and residents in Telangana cities/towns.",
        "required_documents": "Not applicable (community scheme)"
    },
    {
        "policy_name": "2BHK Housing Scheme",
        "policy_text": "Telangana Government provides 2BHK houses free of cost to eligible poor families in both rural and urban areas.",
        "summary": "Free 2BHK houses for economically weaker sections.",
        "eligibility": "Poor families without own house, income criteria apply.",
        "required_documents": "Aadhaar, Income certificate, Ration card, Land ownership proof (if any)"
    },
    {
        "policy_name": "Ayushman Bharat – PMJAY",
        "policy_text": "Provides ₹5 lakh per family per year for secondary and tertiary care hospitalization to poor and vulnerable families.",
        "summary": "Health insurance cover of ₹5 lakh per family for hospital treatment.",
        "eligibility": "Families identified as poor as per SECC 2011 data (also covers many in Telangana).",
        "required_documents": "Ayushman card, Aadhaar, Ration card"
    }
]

# ────────────────────────────────────────────────
# Database helpers
# ────────────────────────────────────────────────
def get_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print("Connected to MySQL successfully")
        return conn
    except Error as e:
        print(f"Connection error: {e}")
        raise

def policy_exists(cursor, policy_name):
    cursor.execute("SELECT policy_id FROM policies WHERE policy_name = %s", (policy_name,))
    return cursor.fetchone() is not None

# ────────────────────────────────────────────────
# Load policies into DB
# ────────────────────────────────────────────────
def load_sample_policies():
    conn = get_connection()
    cursor = conn.cursor()
    
    insert_count = 0
    skip_count = 0
    
    try:
        for policy in sample_policies:
            if policy_exists(cursor, policy["policy_name"]):
                skip_count += 1
                print(f"Skipped existing policy: {policy['policy_name']}")
                continue
            
            query = """
            INSERT INTO policies 
            (policy_name, policy_text, summary, eligibility, required_documents)
            VALUES (%s, %s, %s, %s, %s)
            """
            values = (
                policy["policy_name"],
                policy["policy_text"],
                policy["summary"],
                policy["eligibility"],
                policy["required_documents"]
            )
            
            cursor.execute(query, values)
            insert_count += 1
            print(f"Inserted: {policy['policy_name']}")
        
        conn.commit()
        print(f"\nSuccess! Inserted {insert_count} new policies, skipped {skip_count} existing ones.")
        
    except Error as e:
        print(f"Error during insertion: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()
        print("Database connection closed.")

# ────────────────────────────────────────────────
# Main execution
# ────────────────────────────────────────────────
if __name__ == "__main__":
    print("Starting sample policies generation and load...")
    load_sample_policies()
    print("Done!")