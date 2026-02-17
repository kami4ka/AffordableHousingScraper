import json
import logging
import os
import time
from typing import Dict, List, Optional

import requests

from config import (
    SCRAPINGANT_API_URL,
    AFFORDABLE_HOUSING_API_URL,
    AFFORDABLE_HOUSING_BASE_URL,
    PROXY_COUNTRY,
    BROWSER,
    DEFAULT_TIMEOUT,
    MAX_RETRIES,
    RETRY_DELAY,
    DEFAULT_ITEMS_PER_PAGE,
    DEFAULT_RADIUS,
    DEFAULT_SORT,
)
from models import RentalListing
from utils import format_address, compute_bathrooms, truncate_description, safe_int

logger = logging.getLogger(__name__)


class AffordableHousingScraper:
    def __init__(
        self,
        api_key: str,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        self.api_key = api_key or os.environ.get("SCRAPINGANT_API_KEY", "")
        if not self.api_key:
            raise ValueError(
                "ScrapingAnt API key required. Set SCRAPINGANT_API_KEY env var or use --api-key."
            )
        self.timeout = timeout
        self.session = requests.Session()

    def _build_request_body(
        self,
        center: str,
        min_lat: str,
        max_lat: str,
        min_lon: str,
        max_lon: str,
        page: int = 1,
        items_per_page: int = DEFAULT_ITEMS_PER_PAGE,
        radius: int = DEFAULT_RADIUS,
        sort: str = DEFAULT_SORT,
        property_type_categories: str = "",
    ) -> str:
        """Build the JSON request body for the AffordableHousing search API."""
        pos = f"{max_lat},{max_lon},{min_lat},{min_lon}"
        body = {
            "searchParameters": {
                "center": center,
                "itemsPerPage": items_per_page,
                "maxLatitude": max_lat,
                "maxLongitude": max_lon,
                "minLatitude": min_lat,
                "minLongitude": min_lon,
                "page": page,
                "pos": pos,
                "propertyTypeCategories": property_type_categories,
                "radius": radius,
                "sortExpression": sort,
            }
        }
        return json.dumps(body)

    def _fetch_page(self, request_body: str) -> Optional[Dict]:
        """Fetch a page via ScrapingAnt POST and return parsed JSON."""
        sa_params = {
            "url": AFFORDABLE_HOUSING_API_URL,
            "x-api-key": self.api_key,
            "browser": BROWSER,
            "proxy_country": PROXY_COUNTRY,
        }

        for attempt in range(MAX_RETRIES):
            try:
                logger.debug(f"Fetching (attempt {attempt + 1})")
                response = self.session.post(
                    SCRAPINGANT_API_URL,
                    params=sa_params,
                    data=request_body,
                    timeout=self.timeout,
                )

                if response.status_code == 429:
                    wait = RETRY_DELAY * (2 ** attempt)
                    logger.warning(f"Rate limited (429). Waiting {wait}s...")
                    time.sleep(wait)
                    continue

                response.raise_for_status()
                data = json.loads(response.text)
                return data

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.debug(f"Response text: {response.text[:500]}")
                return None
            except requests.exceptions.RequestException as e:
                logger.warning(
                    f"Attempt {attempt + 1}/{MAX_RETRIES} failed: {e}"
                )
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    logger.error(f"All {MAX_RETRIES} attempts failed")
                    return None

        return None

    def _parse_listings(self, data: Dict) -> List[RentalListing]:
        """Extract RentalListing objects from AffordableHousing API JSON response."""
        items = data.get("listings", [])
        listings = []

        for item in items:
            try:
                seo_url = item.get("SeoFriendlyRentalUrl", "")
                full_url = (
                    f"{AFFORDABLE_HOUSING_BASE_URL}{seo_url}" if seo_url else ""
                )

                spotlight = item.get("SpotlightData") or {}

                listing = RentalListing(
                    community_id=str(item.get("CommunityId", "")),
                    title=item.get("Title", ""),
                    property_type=item.get("PropertyTypeCategory", ""),
                    address=format_address(item),
                    city=item.get("City", ""),
                    county=item.get("County", ""),
                    state=item.get("State", ""),
                    zip_code=item.get("Zip", ""),
                    rent_min=item.get("MinAskingRent"),
                    rent_max=item.get("MaxAskingRent"),
                    bedrooms_min=item.get("MinBedroomCount"),
                    bedrooms_max=item.get("MaxBedroomCount"),
                    bathrooms_min=compute_bathrooms(
                        item.get("MinFullBathCount"),
                        item.get("MinHalfBathCount"),
                    ),
                    bathrooms_max=compute_bathrooms(
                        item.get("MaxFullBathCount"),
                        item.get("MaxHalfBathCount"),
                    ),
                    sqft_min=safe_int(item.get("MinLivingArea")),
                    sqft_max=safe_int(item.get("MaxLivingArea")),
                    year_built=safe_int(item.get("YearBuilt")),
                    unit_count=item.get("UnitCount"),
                    lat=item.get("Latitude"),
                    lon=item.get("Longitude"),
                    url=full_url,
                    photo_url=item.get("Photo", ""),
                    description=truncate_description(item.get("Description", "")),
                    availability=item.get("AvailabilityText", ""),
                    section8=item.get("ShowSection8Badge", False),
                    income_restricted=item.get("IsIncomeRestricted", False),
                    pets_allowed=spotlight.get("PetsAllowed", False),
                    premium_listing=item.get("IsPremiumListing", False),
                )
                listings.append(listing)
            except Exception as e:
                logger.warning(f"Failed to parse listing: {e}")
                continue

        return listings

    def scrape(
        self,
        center: str,
        min_lat: str,
        max_lat: str,
        min_lon: str,
        max_lon: str,
        page: int = 1,
        max_pages: int = 0,
        items_per_page: int = DEFAULT_ITEMS_PER_PAGE,
        radius: int = DEFAULT_RADIUS,
        sort: str = DEFAULT_SORT,
        property_type_categories: str = "",
    ) -> List[RentalListing]:
        """Scrape AffordableHousing rental listings with pagination.

        Pagination is page-based via the JSON body 'page' field.
        """
        all_listings = []
        current_page = page

        while True:
            request_body = self._build_request_body(
                center=center,
                min_lat=min_lat,
                max_lat=max_lat,
                min_lon=min_lon,
                max_lon=max_lon,
                page=current_page,
                items_per_page=items_per_page,
                radius=radius,
                sort=sort,
                property_type_categories=property_type_categories,
            )

            logger.info(f"Fetching page {current_page}")

            data = self._fetch_page(request_body)
            if not data:
                logger.error("Failed to fetch data, stopping.")
                break

            listings = self._parse_listings(data)
            if not listings:
                logger.info("No more listings found, stopping.")
                break

            all_listings.extend(listings)

            params = data.get("searchListingsParameters", {})
            total_pages = params.get("PageCount", 1)
            total_items = params.get("ItemCount", 0)

            logger.info(
                f"Page {current_page}/{total_pages}: got {len(listings)} listings "
                f"(total so far: {len(all_listings)}/{total_items})"
            )

            if current_page >= total_pages:
                logger.info("Reached last page.")
                break

            if max_pages > 0 and (current_page - page + 1) >= max_pages:
                logger.info(f"Reached max pages limit ({max_pages}).")
                break

            current_page += 1

        logger.info(f"Scraping complete. Total listings: {len(all_listings)}")
        return all_listings
