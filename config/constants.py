# RBI circular URLs to monitor
RBI_URLS = [
    "https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=12345",  # example
    "https://www.rbi.org.in/Scripts/NotificationUser.aspx",
]

REGULATOR_SCRAPER_SOURCES = [
    {
        "name": "RBI",
        "list_url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx",
    },
    {
        "name": "SEBI",
        "list_url": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&smid=0&ssid=7",
    },
    {
        "name": "MCA",
        "list_url": "https://www.mca.gov.in/content/mca/global/en/home.html",
    },
]

# Business domains that regulations can impact
BUSINESS_DOMAINS = {
    "lending": ["loan", "interest rate", "EMI", "credit", "lending", "borrower", "NPA"],
    "kyc": ["KYC", "know your customer", "AML", "identity", "verification", "due diligence"],
    "payments": ["payment", "UPI", "NEFT", "RTGS", "wallet", "settlement"],
    "deposits": ["deposit", "savings", "FD", "fixed deposit", "recurring"],
    "forex": ["forex", "foreign exchange", "FEMA", "remittance", "export"],
    "capital": ["capital adequacy", "CAR", "tier 1", "tier 2", "Basel"],
}

# Impact severity keywords
HIGH_IMPACT_KEYWORDS = ["must", "shall", "mandatory", "prohibited", "immediately", "penalty", "fine"]
MEDIUM_IMPACT_KEYWORDS = ["should", "recommended", "advised", "within 30 days", "within 60 days"]
LOW_IMPACT_KEYWORDS = ["may", "can", "optional", "encouraged", "guidance"]

# Common financial language that hints at measurable impact
FINANCIAL_INDICATOR_KEYWORDS = [
    "interest rate", "cap", "limit", "fee", "penalty", "exposure", "non-performing",
    "revenue", "cost", "margin", "loss", "income", "charge", "liability"
]

# Deadline phrases we look for in regulatory text
DEADLINE_PATTERNS = [
    r"within\s+\d+\s+(days|working days|weeks|months)",
    r"by\s+[A-Za-z]+\s+\d{1,2},\s*\d{4}",
    r"from\s+the\s+date\s+of\s+this\s+circular",
]

# Confidence thresholds
CONFIDENCE_HIGH = 0.90
CONFIDENCE_MEDIUM = 0.75
CONFIDENCE_LOW = 0.60
