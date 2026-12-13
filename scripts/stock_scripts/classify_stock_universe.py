import re
from pathlib import Path

import pandas as pd


# =========================================================
# PATHS
# =========================================================

INPUT_FILE = Path("data/processed/us_stock_universe_raw.csv")

OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def is_yes(value):
    return str(value).strip().upper() in {
        "Y", "YES", "TRUE", "1"
    }


def normalize_text(value):
    if pd.isna(value):
        return ""

    return re.sub(r"\s+", " ", str(value).upper()).strip()


def matches_pattern(text, patterns):
    return any(re.search(pattern, text) for pattern in patterns)


# =========================================================
# SPECIAL TICKER CLASSIFICATION
# =========================================================

# ---------------------------------------------------------
# Royalty Trusts
# ---------------------------------------------------------

ROYALTY_TRUST_TICKERS = {
    "CRT",
    "MSB",
    "MTR",
    "NRT",
    "PBT",
    "SBR",
    "SJT",
}


# ---------------------------------------------------------
# Closed-End / Investment Funds
# ---------------------------------------------------------

CLOSED_END_FUND_TICKERS = {
    "BCAT",
    "BIT",
    "BMEZ",
    "BMN",
    "BOE",
    "BST",
    "BSTZ",
    "BTX",
    "ECAT",
    "EFT",
    "ETX",
    "EVF",
    "EVN",
    "FFA",
    "FINS",
    "FMY",
    "FT",
    "FTF",
    "FTHY",
    "GAB",
    "GDV",
    "GGT",
    "GGZ",
    "GRX",
    "GUT",
    "IGI",
    "IIM",
    "IQI",
    "JHI",
    "JHS",
    "OIA",
    "RGT",
    "RMT",
    "RVT",
    "VCV",
    "VGM",
    "VKI",
    "VKQ",
    "VMO",
    "VPV",
    "VTN",
    "VVR",
    "XFLT",
}


# ---------------------------------------------------------
# REITs / Real Estate Operating Companies
# ---------------------------------------------------------

REIT_TICKERS = {
    "ADAM",
    "DHC",
    "ILPT",
    "OPI",
    "SEVN",
    "SUNS",
    "SVC",
    "WHLR",

    "AAT",
    "ABR",
    "AHRT",
    "AHT",
    "AKR",
    "BDN",
    "BXMT",
    "CHCT",
    "CLDT",
    "CMTG",
    "COLD",
    "CPT",
    "DLR",
    "EPRT",
    "ESS",
    "FBRT",
    "FCPT",
    "FR",
    "FRT",
    "GPMT",
    "HR",
    "IRT",
    "KREF",
    "KRG",
    "LFT",
    "MITT",
    "MPT",
    "NXDT",
    "NXRT",
    "PEB",
    "PINE",
    "PMT",
    "RPT",
    "RWT",
    "TRTX",
    "UHT",
    "VNO",
}


# ---------------------------------------------------------
# Companies containing TRUST in their name
# but NOT investment trusts
# ---------------------------------------------------------

TRUST_COMPANY_EXCEPTIONS = {
    "CTBI",   # Community Trust Bancorp - bank
    "NTRS",   # Northern Trust Corporation
    "WASH",    # Washington Trust Bancorp
}


# =========================================================
# CLASSIFICATION PATTERNS
# =========================================================

WARRANT_PATTERNS = [
    r"\bWARRANTS?\b",
]

RIGHT_PATTERNS = [
    r"\bRIGHTS?\b",
]

UNIT_PATTERNS = [
    r"\bUNITS?\b",
    r"EACH CONSISTING OF",
]

PREFERRED_PATTERNS = [
    r"\bPREFERRED\b",
    r"\bPREFERENCE SHARES?\b",
]

DEBT_PATTERNS = [
    r"\bBONDS?\b",
    r"\bNOTES?\b",
    r"\bDEBENTURES?\b",
    r"\bCOMMERCIAL PAPER\b",
]

ADR_PATTERNS = [
    r"\bAMERICAN DEPOSITARY\b",
    r"\bAMERICAN DEPOSITORY\b",
    r"\bADR\b",
    r"\bADS\b",
]

COMMON_STOCK_PATTERNS = [
    r"\bCOMMON STOCK\b",
    r"\bCOMMON SHARES?\b",
    r"\bORDINARY SHARES?\b",
    r"\bORDINARY SHARE\b",
]

ROYALTY_TRUST_PATTERNS = [
    r"\bROYALTY TRUST\b",
    r"\bROYALTY TRUSTS\b",
]

REIT_PATTERNS = [
    r"\bREIT\b",
    r"\bREAL ESTATE INVESTMENT TRUST\b",
]

CLOSED_END_FUND_PATTERNS = [
    r"\bCLOSED END FUND\b",
    r"\bCLOSED-END FUND\b",
    r"\bMUNICIPAL INCOME TRUST\b",
    r"\bMUNICIPAL OPPORTUNITY TRUST\b",
    r"\bMUNICIPAL VALUE TRUST\b",
    r"\bMUNICIPAL TRUST\b",
    r"\bTERM TRUST\b",
    r"\bTERM FUND\b",
    r"\bINVESTMENT TRUST\b",
    r"\bINCOME SECURITIES TRUST\b",
    r"\bFLOATING RATE INCOME TRUST\b",
    r"\bSENIOR INCOME TRUST\b",
    r"\bDIVIDEND INCOME TRUST\b",
    r"\bEQUITY INCOME TRUST\b",
    r"\bCAPITAL ALLOCATION TRUST\b",
    r"\bCAPITAL ALLOCATION FUND\b",
    r"\bMULTI-SECTOR INCOME TRUST\b",
    r"\bMULTISECTOR INCOME TRUST\b",
    r"\bOPPORTUNITY TRUST\b",
    r"\bVALUE TRUST\b",
    r"\bSMALL-CAP TRUST\b",
    r"\bSMALL CAP TRUST\b",
    r"\bMICRO-CAP TRUST\b",
    r"\bMICRO CAP TRUST\b",
    r"\bGLOBAL TRUST\b",
    r"\bHEALTHCARE TRUST\b",
    r"\bHEALTHCARE AND WELLNESS TRUST\b",
    r"\bUTILITY TRUST\b",
    r"\bSCIENCE AND TECHNOLOGY TRUST\b",
    r"\bTECHNOLOGY TRUST\b",
    r"\bHIGH YIELD FUND\b",
    r"\bINCOME FUND\b",
    r"\bMORTGAGE FUND\b",
    r"\bMUNICIPAL FUND\b",
    r"\bEQUITY FUND\b",
    r"\bBOND FUND\b",
    r"\bCREDIT FUND\b",
    r"\bALLOCATION FUND\b",
    r"\bINVESTMENT FUND\b",
    r"\bFUND\b",
]


# =========================================================
# CLASSIFICATION FUNCTION
# =========================================================

def classify_security(row):

    symbol = normalize_text(row.get("Original_Symbol", ""))
    name = normalize_text(row.get("Company_Name", ""))

    etf_flag = is_yes(row.get("ETF", ""))
    nextshares_flag = is_yes(row.get("NextShares", ""))

    # -----------------------------------------------------
    # 1. ETFs
    # -----------------------------------------------------

    if etf_flag:
        return "ETF"

    # -----------------------------------------------------
    # 2. Test securities
    # -----------------------------------------------------

    if is_yes(row.get("Test Issue", "")):
        return "Test Security"

    # -----------------------------------------------------
    # 3. Warrants
    # -----------------------------------------------------

    if matches_pattern(name, WARRANT_PATTERNS):
        return "Warrant"

    if re.search(r"\bADW\b", symbol):
        return "Warrant"

    # -----------------------------------------------------
    # 4. Rights
    # -----------------------------------------------------

    if matches_pattern(name, RIGHT_PATTERNS):
        return "Right"

    # -----------------------------------------------------
    # 5. Units
    # -----------------------------------------------------

    if matches_pattern(name, UNIT_PATTERNS):
        return "Unit"

    # -----------------------------------------------------
    # 6. Preferred securities
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bPREFERRED\b",
        r"\bPREFERENCE SHARES?\b",
        r"\bDEPOSITARY PREFERRED\b",
    ]):
        return "Preferred Stock"

    # -----------------------------------------------------
    # 7. Debt securities
    # -----------------------------------------------------

    if matches_pattern(name, DEBT_PATTERNS + [
        r"\bFLOATING RATE CERTIFICATE\b",
    ]):
        return "Debt Security"

    # -----------------------------------------------------
    # 8. ETNs and structured products
    # -----------------------------------------------------

    if nextshares_flag or matches_pattern(name, [
        r"\bETN\b",
        r"\bETVS?\b",
        r"\bEXCHANGE TRADED NOTES?\b",
        r"\bLEVERAGED ETN\b",
        r"\bSTRUCTURED PRODUCT\b",
    ]):
        return "ETN / Structured Product"

    # -----------------------------------------------------
    # 9. ADR / ADS
    # -----------------------------------------------------

    if matches_pattern(name, ADR_PATTERNS):
        return "ADR / ADS"

    # -----------------------------------------------------
    # 10. Generic Depositary Shares
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bDEPOSITARY SHARES?\b",
        r"\bDEPOSITORY SHARES?\b",
    ]):
        return "Depositary Shares - Review"

    # -----------------------------------------------------
    # 11. Partnership interests
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bLIMITED PARTNERSHIP\b",
        r"\bLIMITED PARTNER INTERESTS?\b",
        r"\bPARTNERSHIP INTERESTS?\b",
        r"\bCOMMON UNITS\b",
    ]):
        return "Partnership Interest"

    # -----------------------------------------------------
    # 12. Subordinate / limited voting shares
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bSUBORDINATE VOTING SHARES?\b",
        r"\bLIMITED VOTING SHARES?\b",
    ]):
        return "Subordinate Voting Shares"

    # -----------------------------------------------------
    # 13. Ordinary shares
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bORDINARY SHARES?\b",
        r"\bORD SHARES?\b",
    ]):
        return "Ordinary Shares"

    # -----------------------------------------------------
    # 14. Registered shares
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bREGISTERED SHARES?\b",
        r"\bREGISTRY SHARES?\b",
    ]):
        return "Registered Shares"

    # -----------------------------------------------------
    # 15. Class A / B / C capital stock
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bCLASS [ABC] CAPITAL STOCK\b",
        r"\bCLASS [ABC] COMMON\b",
        r"\bCLASS [ABC] COMMON STOCK\b",
    ]):
        return "Class A/B/C Common Equity"

    # -----------------------------------------------------
    # 16. Royalty Trusts
    # -----------------------------------------------------

    if (
        symbol in ROYALTY_TRUST_TICKERS
        or matches_pattern(name, ROYALTY_TRUST_PATTERNS)
    ):
        return "Royalty Trust"

    # -----------------------------------------------------
    # 17. REITs
    # -----------------------------------------------------

    if (
        symbol in REIT_TICKERS
        or matches_pattern(name, REIT_PATTERNS)
    ):
        return "REIT / Equity"

    # -----------------------------------------------------
    # 18. Trust companies - known exceptions
    # -----------------------------------------------------

    if symbol in TRUST_COMPANY_EXCEPTIONS:
        return "Common Stock"

    # -----------------------------------------------------
    # 19. Closed-End / Investment Funds
    # -----------------------------------------------------

    if (
        symbol in CLOSED_END_FUND_TICKERS
        or matches_pattern(name, CLOSED_END_FUND_PATTERNS)
    ):
        return "Closed-End / Investment Fund"

    # -----------------------------------------------------
    # 20. Common equity
    # -----------------------------------------------------

    if matches_pattern(name, COMMON_STOCK_PATTERNS):
        return "Common Stock"

    if re.search(r"\bCOMMON\b", name):
        return "Common Stock"

    # -----------------------------------------------------
    # 21. Remaining trusts
    # -----------------------------------------------------

    if matches_pattern(name, [
        r"\bTRUST\b",
        r"\bSHARES OF BENEFICIAL INTEREST\b",
        r"\bFUND\b",
        r"\bCOMMODITY POOL\b",
    ]):
        return "Fund / Trust - Review"

    # -----------------------------------------------------
    # 22. Unclassified equity
    # -----------------------------------------------------

    return "Equity - Unspecified"


# =========================================================
# ELIGIBILITY FUNCTION
# =========================================================

def determine_eligibility(row):

    category = row["Security_Category"]

    # -----------------------------------------------------
    # Test issues
    # -----------------------------------------------------

    if is_yes(row.get("Test Issue", "")):
        return "Exclude"

    # -----------------------------------------------------
    # Missing ticker
    # -----------------------------------------------------

    if is_yes(row.get("Missing_Symbol", "")):
        return "Review"

    # -----------------------------------------------------
    # ETFs
    # -----------------------------------------------------

    if category == "ETF":
        return "Separate"

    # -----------------------------------------------------
    # Separate investment universe
    # -----------------------------------------------------

    separate_categories = {
        "Closed-End / Investment Fund",
        "Royalty Trust",
    }

    if category in separate_categories:
        return "Separate"

    # -----------------------------------------------------
    # Excluded securities
    # -----------------------------------------------------

    excluded = {
        "Warrant",
        "Right",
        "Unit",
        "Preferred Stock",
        "Debt Security",
        "ETN / Structured Product",
        "Partnership Interest",
    }

    if category in excluded:
        return "Exclude"

    # -----------------------------------------------------
    # Eligible equity
    # -----------------------------------------------------

    eligible = {
        "Common Stock",
        "Class A/B/C Common Equity",
        "Ordinary Shares",
        "Subordinate Voting Shares",
        "Registered Shares",
        "ADR / ADS",
        "REIT / Equity",
    }

    if category in eligible:
        return "Eligible"

    # -----------------------------------------------------
    # Ambiguous instruments
    # -----------------------------------------------------

    return "Review"


# =========================================================
# EXCLUSION REASON
# =========================================================

def get_exclusion_reason(row):

    status = row["Eligibility_Status"]
    category = row["Security_Category"]

    if status == "Eligible":
        return ""

    if status == "Separate":

        if category == "ETF":
            return "ETF maintained in a separate universe"

        if category == "Closed-End / Investment Fund":
            return "Investment fund maintained separately"

        if category == "Royalty Trust":
            return "Royalty trust maintained separately"

        return "Maintained in a separate universe"

    if status == "Exclude":

        if is_yes(row.get("Test Issue", "")):
            return "Test issue"

        return f"Non-common security: {category}"

    if status == "Review":

        if category == "Unknown":
            return "Security type could not be identified"

        if category == "Fund / Trust - Review":
            return "Trust or fund requires verification"

        if is_yes(row.get("Missing_Symbol", "")):
            return "Missing ticker symbol"

        if category == "Depositary Shares - Review":
            return "Depositary shares require verification"

        return "Requires manual review"

    return "Unclassified"


# =========================================================
# MAIN PIPELINE
# =========================================================

def main():

    print("Reading stock universe...")

    df = pd.read_csv(INPUT_FILE, dtype=str)

    print("Initial records:", len(df))

    # -----------------------------------------------------
    # Classification
    # -----------------------------------------------------

    print("\nClassifying securities...")

    df["Security_Category"] = df.apply(
        classify_security,
        axis=1
    )

    df["Eligibility_Status"] = df.apply(
        determine_eligibility,
        axis=1
    )

    df["Exclusion_Reason"] = df.apply(
        get_exclusion_reason,
        axis=1
    )

    # -----------------------------------------------------
    # Create datasets
    # -----------------------------------------------------

    common_candidates = df[
        df["Eligibility_Status"] == "Eligible"
    ].copy()

    etf_universe = df[
        df["Security_Category"] == "ETF"
    ].copy()

    closed_end_funds = df[
        df["Security_Category"] == "Closed-End / Investment Fund"
    ].copy()

    royalty_trusts = df[
        df["Security_Category"] == "Royalty Trust"
    ].copy()

    reit_universe = df[
        df["Security_Category"] == "REIT / Equity"
    ].copy()

    excluded = df[
        df["Eligibility_Status"] == "Exclude"
    ].copy()

    review = df[
        df["Eligibility_Status"] == "Review"
    ].copy()

    # -----------------------------------------------------
    # Save outputs
    # -----------------------------------------------------

    outputs = {
        "us_stock_universe_classified.csv": df,
        "us_common_stock_candidates.csv": common_candidates,
        "us_etf_universe.csv": etf_universe,
        "us_closed_end_funds.csv": closed_end_funds,
        "us_royalty_trusts.csv": royalty_trusts,
        "us_reit_universe.csv": reit_universe,
        "excluded_securities.csv": excluded,
        "securities_requiring_review.csv": review,
    }

    print("\nSaving output files...")

    for filename, dataset in outputs.items():

        output_path = OUTPUT_DIR / filename

        dataset.to_csv(output_path, index=False)

        print(f"{filename}: {len(dataset):,} records")

    # -----------------------------------------------------
    # Classification report
    # -----------------------------------------------------

    print("\n" + "=" * 60)
    print("STOCK UNIVERSE CLASSIFICATION REPORT")
    print("=" * 60)

    print("\nSecurity Categories:")

    print(
        df["Security_Category"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nEligibility Status:")

    print(
        df["Eligibility_Status"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nFinal Dataset Sizes:")

    print(f"Original Universe: {len(df):,}")
    print(f"Eligible Stock Candidates: {len(common_candidates):,}")
    print(f"ETF Universe: {len(etf_universe):,}")
    print(f"Closed-End Funds: {len(closed_end_funds):,}")
    print(f"Royalty Trusts: {len(royalty_trusts):,}")
    print(f"REIT Universe: {len(reit_universe):,}")
    print(f"Excluded Securities: {len(excluded):,}")
    print(f"Manual Review: {len(review):,}")

    print("\n" + "=" * 60)
    print("CLASSIFICATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()