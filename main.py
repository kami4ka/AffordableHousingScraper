import argparse
import logging
import os
import sys

from config import (
    DEFAULT_OUTPUT_PATH,
    DEFAULT_ITEMS_PER_PAGE,
    DEFAULT_RADIUS,
    DEFAULT_SORT,
)
from models import ListingCollection
from scraper import AffordableHousingScraper


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scrape rental listings from AffordableHousing.com via ScrapingAnt"
    )
    parser.add_argument(
        "--center",
        required=True,
        help="Search center as 'longitude,latitude' (e.g. '-87.6437,41.9306')",
    )
    parser.add_argument(
        "--bounds",
        nargs=4,
        type=str,
        required=True,
        metavar=("MIN_LAT", "MAX_LAT", "MIN_LON", "MAX_LON"),
        help="Geographic bounds: min_lat max_lat min_lon max_lon",
    )
    parser.add_argument(
        "--page", type=int, default=1, help="Starting page number (default: 1)"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=0,
        help="Max pages to fetch. 0 = all pages (default: 0)",
    )
    parser.add_argument(
        "--items-per-page",
        type=int,
        default=DEFAULT_ITEMS_PER_PAGE,
        help=f"Items per page (default: {DEFAULT_ITEMS_PER_PAGE})",
    )
    parser.add_argument(
        "--radius",
        type=int,
        default=DEFAULT_RADIUS,
        help=f"Search radius in miles (default: {DEFAULT_RADIUS})",
    )
    parser.add_argument(
        "--sort",
        default=DEFAULT_SORT,
        help=f"Sort expression (default: '{DEFAULT_SORT}')",
    )
    parser.add_argument(
        "--property-types",
        default="",
        help="Property type categories filter (e.g. 'Apartment', 'House')",
    )
    parser.add_argument(
        "--output", "-o", default=DEFAULT_OUTPUT_PATH, help="Output CSV file path"
    )
    parser.add_argument(
        "--json", action="store_true", help="Also export as JSON"
    )
    parser.add_argument(
        "--api-key", help="ScrapingAnt API key (or set SCRAPINGANT_API_KEY env var)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose logging"
    )
    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    api_key = args.api_key or os.environ.get("SCRAPINGANT_API_KEY", "")
    if not api_key:
        logger.error(
            "ScrapingAnt API key required. Set SCRAPINGANT_API_KEY env var or use --api-key."
        )
        return 1

    min_lat, max_lat, min_lon, max_lon = args.bounds

    try:
        scraper = AffordableHousingScraper(api_key=api_key)
        listings = scraper.scrape(
            center=args.center,
            min_lat=min_lat,
            max_lat=max_lat,
            min_lon=min_lon,
            max_lon=max_lon,
            page=args.page,
            max_pages=args.max_pages,
            items_per_page=args.items_per_page,
            radius=args.radius,
            sort=args.sort,
            property_type_categories=args.property_types,
        )

        if not listings:
            logger.warning("No listings found.")
            return 1

        collection = ListingCollection()
        added = collection.add_many(listings)
        logger.info(f"Collected {added} unique listings ({len(listings)} total)")

        # Ensure output directory exists
        output_dir = os.path.dirname(args.output)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        collection.to_csv(args.output)
        logger.info(f"Saved {len(collection)} listings to {args.output}")

        if args.json:
            json_path = args.output.rsplit(".", 1)[0] + ".json"
            collection.to_json(json_path)
            logger.info(f"Saved JSON to {json_path}")

        return 0

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return 1
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        return 0


if __name__ == "__main__":
    sys.exit(main())
