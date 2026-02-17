import os

# ScrapingAnt API
SCRAPINGANT_API_URL = "https://api.scrapingant.com/v2/general"
SCRAPINGANT_API_KEY = os.environ.get("SCRAPINGANT_API_KEY", "")

# AffordableHousing API
AFFORDABLE_HOUSING_API_URL = (
    "https://www.affordablehousing.com/v4/AjaxHandler?message=SearchListings"
)
AFFORDABLE_HOUSING_BASE_URL = "https://www.affordablehousing.com"

# ScrapingAnt request settings
PROXY_COUNTRY = "US"
BROWSER = "false"

# Request settings
DEFAULT_TIMEOUT = 120
MAX_RETRIES = 3
RETRY_DELAY = 2

# AffordableHousing API defaults
DEFAULT_ITEMS_PER_PAGE = 20
DEFAULT_RADIUS = 45
DEFAULT_SORT = "LastUpdate Desc"

# Output
DEFAULT_OUTPUT_PATH = "output/affordable_housing_rentals.csv"

CSV_FIELDS = [
    "community_id",
    "title",
    "property_type",
    "address",
    "city",
    "county",
    "state",
    "zip_code",
    "rent_min",
    "rent_max",
    "bedrooms_min",
    "bedrooms_max",
    "bathrooms_min",
    "bathrooms_max",
    "sqft_min",
    "sqft_max",
    "year_built",
    "unit_count",
    "lat",
    "lon",
    "url",
    "photo_url",
    "description",
    "availability",
    "section8",
    "income_restricted",
    "pets_allowed",
    "premium_listing",
    "date_scraped",
]
