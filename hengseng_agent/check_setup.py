
import sys
import csv
import importlib.util

from hengseng_agent import settings


def main():
    print("\n========== PROJECT SETUP CHECK ==========\n")

    # 1. Check Python version
    print("Python version:", sys.version.split()[0])

    if sys.version_info < (3, 11):
        print("ERROR: Apify's current Python client requires Python 3.11+.")
        return

    print("Python version check: PASSED")

    # 2. Check installed packages
    packages = {
        "apify_client": "Apify Client",
        "exa_py": "Exa SDK",
        "dotenv": "Python Dotenv",
        "pandas": "Pandas",
        "numpy": "NumPy",
        "yfinance": "YFinance",
        "sklearn": "Scikit-learn",
        "streamlit": "Streamlit",
        "plotly": "Plotly",
    }

    print("\nChecking Python libraries:")

    missing = []

    for module, name in packages.items():
        installed = importlib.util.find_spec(module) is not None

        status = "OK" if installed else "MISSING"
        print(f"{name}: {status}")

        if not installed:
            missing.append(name)

    # 3. Check API credentials without revealing them
    print("\nChecking API credentials:")

    print(
        "Apify token:",
        "CONFIGURED" if settings.APIFY_API_TOKEN else "MISSING"
    )

    print(
        "Exa API key:",
        "CONFIGURED" if settings.EXA_API_KEY else "MISSING"
    )

    # 4. Check stock configuration
    print("\nChecking stock configuration:")

    try:
        with open(settings.ASSETS_FILE, encoding="utf-8") as file:
            assets = list(csv.DictReader(file))

        print("Number of configured stocks:", len(assets))

        for asset in assets:
            print(
                f"{asset['company']} - "
                f"{asset['ticker']} ({asset['exchange']})"
            )

    except (FileNotFoundError, KeyError) as error:
        print("Stock configuration error:", error)
        return

    # 5. Final result
    print("\n========================================")

    if missing:
        print("SETUP INCOMPLETE: Missing libraries:", missing)

    elif not settings.APIFY_API_TOKEN or not settings.EXA_API_KEY:
        print("SETUP INCOMPLETE: Please configure your API credentials.")

    elif len(assets) != 10:
        print("SETUP INCOMPLETE: Expected 10 stocks.")

    else:
        print("SUCCESS: PROJECT STRUCTURE IS READY!")

    print("========================================\n")


if __name__ == "__main__":
    main()
