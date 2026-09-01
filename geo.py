"""
Geographic lookup for the 53 markets in the Hass Avocado Board dataset.

Two things live here:

1. COORDS  - approximate lat/lon for every `geography` value, so markets can be
             plotted on a map. Multi-city markets (e.g. "Cincinnati/Dayton") get
             a point roughly midway between the cities; aggregate regions get a
             rough geographic centroid of the area they cover.

2. LEVEL   - whether a geography is a single metro market or an aggregate that
             already contains other markets. This matters: summing `total_volume`
             across a mix of the two double-counts, because the aggregates
             overlap the metros they contain.
"""

# --- Coordinates -----------------------------------------------------------
# (latitude, longitude)
COORDS = {
    # Metro markets
    "Albany": (42.65, -73.76),
    "Atlanta": (33.75, -84.39),
    "Baltimore/Washington": (39.10, -77.05),
    "Boise": (43.62, -116.20),
    "Boston": (42.36, -71.06),
    "Buffalo/Rochester": (43.02, -78.20),
    "Charlotte": (35.23, -80.84),
    "Chicago": (41.88, -87.63),
    "Cincinnati/Dayton": (39.55, -84.30),
    "Columbus": (39.96, -83.00),
    "Dallas/Ft. Worth": (32.78, -96.80),
    "Denver": (39.74, -104.99),
    "Detroit": (42.33, -83.05),
    "Grand Rapids": (42.96, -85.67),
    "Harrisburg/Scranton": (40.60, -76.50),
    "Hartford/Springfield": (41.90, -72.60),
    "Houston": (29.76, -95.37),
    "Indianapolis": (39.77, -86.16),
    "Jacksonville": (30.33, -81.66),
    "Las Vegas": (36.17, -115.14),
    "Los Angeles": (34.05, -118.24),
    "Louisville": (38.25, -85.76),
    "Miami/Ft. Lauderdale": (25.94, -80.20),
    "Nashville": (36.16, -86.78),
    "New Orleans/Mobile": (30.20, -89.50),
    "New York": (40.71, -74.01),
    "Orlando": (28.54, -81.38),
    "Philadelphia": (39.95, -75.17),
    "Phoenix/Tucson": (33.00, -111.70),
    "Pittsburgh": (40.44, -80.00),
    "Portland": (45.52, -122.68),
    "Raleigh/Greensboro": (35.90, -79.30),
    "Richmond/Norfolk": (37.20, -77.00),
    "Roanoke": (37.27, -79.94),
    "Sacramento": (38.58, -121.49),
    "San Diego": (32.72, -117.16),
    "San Francisco": (37.77, -122.42),
    "Seattle": (47.61, -122.33),
    "Spokane": (47.66, -117.43),
    "St. Louis": (38.63, -90.20),
    "Syracuse": (43.05, -76.15),
    "Tampa": (27.95, -82.46),
    # Aggregate regions (state-level or multi-state)
    "California": (36.78, -119.42),
    "Great Lakes": (42.50, -85.00),
    "Midsouth": (36.00, -86.00),
    "Northeast": (42.50, -73.50),
    "Northern New England": (44.50, -71.00),
    "Plains": (41.50, -97.00),
    "South Carolina": (33.84, -81.16),
    "South Central": (33.00, -95.00),
    "Southeast": (32.50, -83.50),
    "West": (40.00, -113.00),
    "West Tex/New Mexico": (32.00, -105.00),
}

# --- Aggregation level -----------------------------------------------------
AGGREGATE_REGIONS = {
    "California",
    "Great Lakes",
    "Midsouth",
    "Northeast",
    "Northern New England",
    "Plains",
    "South Carolina",
    "South Central",
    "Southeast",
    "West",
    "West Tex/New Mexico",
}


def level_of(geography: str) -> str:
    """Return 'Aggregate region' or 'Metro market' for a geography name."""
    return "Aggregate region" if geography in AGGREGATE_REGIONS else "Metro market"


# --- Coarse groupings, useful as preset selections --------------------------
# Purely for convenience in the UI; these are our own buckets, not the
# Hass Avocado Board's official hierarchy.
PRESETS = {
    "West Coast metros": [
        "Los Angeles", "San Diego", "San Francisco", "Sacramento",
        "Portland", "Seattle", "Spokane", "Boise", "Las Vegas",
    ],
    "Northeast metros": [
        "New York", "Boston", "Philadelphia", "Albany", "Syracuse",
        "Buffalo/Rochester", "Hartford/Springfield", "Harrisburg/Scranton",
        "Pittsburgh", "Baltimore/Washington",
    ],
    "Southeast metros": [
        "Atlanta", "Charlotte", "Jacksonville", "Miami/Ft. Lauderdale",
        "Orlando", "Tampa", "Raleigh/Greensboro", "Richmond/Norfolk",
        "Roanoke", "New Orleans/Mobile",
    ],
    "Midwest metros": [
        "Chicago", "Detroit", "Columbus", "Cincinnati/Dayton", "Indianapolis",
        "Grand Rapids", "St. Louis", "Louisville", "Nashville",
    ],
    "Texas & Southwest metros": [
        "Houston", "Dallas/Ft. Worth", "Phoenix/Tucson", "Denver",
    ],
    "All aggregate regions": sorted(AGGREGATE_REGIONS),
}
