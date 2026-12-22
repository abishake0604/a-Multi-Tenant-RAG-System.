
from app.companies.manager import register_company

company_name = input("Enter company name: ")

company = register_company(company_name)

print("\nCompany registered successfully!")

print("Company ID:", company["company_id"])
print("Company Name:", company["company_name"])
print("Status:", company["status"])
print("Created At:", company["created_at"])




