from utils.config_loader import load_all_configs

if __name__ == "__main__":
    configs = load_all_configs("config")

    print("\n[📘] CONFIGURATION SUMMARY (REAL ESTATE ETL):")
    print("- Project:", configs["general"]["project_name"])
    print("- Source URLs:", configs["general"]["source_urls"])
    print("- Database (Staging):", configs["db"]["staging_db"]["database"])
    print("- Schema tables:", list(configs["schema"].keys()))
