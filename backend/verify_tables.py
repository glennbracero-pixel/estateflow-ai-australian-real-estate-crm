
from backend.properties import search_properties


try:
    properties = search_properties(
        suburb="Richmond",
        state="VIC",
        property_type="house",
        listing_status="available",
    )

    print(f"Matching properties: {len(properties)}")

    for property_record in properties:
        print("\nMatching property:")
        print(f"Address: {property_record['address']}")
        print(f"Suburb: {property_record['suburb']}")
        print(f"State: {property_record['state']}")
        print(f"Type: {property_record['property_type']}")
        print(f"Price: AUD ${property_record['price_aud']}")
        print(f"Status: {property_record['listing_status']}")

except Exception as error:
    print("Combined property search failed:")
    print(error)
