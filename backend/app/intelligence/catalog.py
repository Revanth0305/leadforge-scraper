from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VerticalProfile:
    id: str
    name: str
    core_terms: tuple[str, ...]
    brands: tuple[str, ...]
    luxury_proxies: tuple[str, ...]
    wholesale_proxies: tuple[str, ...]


VERTICAL_CATALOG: dict[str, VerticalProfile] = {
    "tiles_sanitary": VerticalProfile(
        id="tiles_sanitary",
        name="Tiles & Sanitaryware",
        core_terms=(
            "tiles and sanitaryware",
            "designer tiles",
            "bath fittings",
            "sanitary ware",
            "vitrified tiles",
        ),
        brands=(
            "Kohler",
            "Jaquar",
            "Kajaria",
            "Somany",
            "Toto",
            "Grohe",
            "Roca",
            "Simpolo",
            "Nexion",
            "Hindware",
            "Cera",
        ),
        luxury_proxies=(
            "luxury showroom",
            "experience centre",
            "flagship studio",
            "architectural gallery",
            "exclusive dealer",
        ),
        wholesale_proxies=(
            "authorized distributor",
            "wholesale dealer",
            "super stockist",
            "project supplier",
        ),
    ),
    "plywood_veneer_laminates": VerticalProfile(
        id="plywood_veneer_laminates",
        name="Plywood, Veneer & Laminates",
        core_terms=(
            "plywood veneer laminates",
            "architectural veneers",
            "decorative laminates",
            "timber and plywood",
            "modular board",
        ),
        brands=(
            "CenturyPly",
            "Greenply",
            "Greenlam",
            "Merino",
            "Royale Touche",
            "Austin Plywood",
            "Duro",
            "Sylvan Ply",
            "Mikasa",
        ),
        luxury_proxies=(
            "experience centre",
            "veneer studio",
            "luxury showroom",
            "exclusive gallery",
            "architectural studio",
        ),
        wholesale_proxies=(
            "timber depot",
            "wholesale distributor",
            "authorized stockist",
            "bulk supplier",
        ),
    ),
    "hardware": VerticalProfile(
        id="hardware",
        name="Architectural Hardware",
        core_terms=(
            "architectural hardware",
            "kitchen hardware fittings",
            "modular furniture fittings",
            "door hardware",
            "glass fittings",
        ),
        brands=(
            "Hettich",
            "Hafele",
            "Ebco",
            "Dormakaba",
            "Yale",
            "Godrej Locking",
            "Ozone",
            "Blum",
        ),
        luxury_proxies=(
            "experience centre",
            "luxury hardware studio",
            "flagship showroom",
            "architectural gallery",
        ),
        wholesale_proxies=(
            "authorized distributor",
            "wholesale hardware",
            "industrial supplier",
            "dealer",
        ),
    ),
    "electrical_lighting": VerticalProfile(
        id="electrical_lighting",
        name="Electrical & Architectural Lighting",
        core_terms=(
            "architectural lighting",
            "designer lighting",
            "luxury chandeliers",
            "commercial electrical",
            "smart lighting automation",
        ),
        brands=(
            "Philips Architectural",
            "Lutron",
            "Schneider Electric",
            "Havells Crabtree",
            "Jaquar Lighting",
            "Wipro Lighting",
            "Legrand",
            "Tisva",
        ),
        luxury_proxies=(
            "lighting studio",
            "luxury lighting showroom",
            "experience centre",
            "automation gallery",
        ),
        wholesale_proxies=(
            "authorized distributor",
            "electrical wholesale",
            "project lighting supplier",
        ),
    ),
    "granite_stones": VerticalProfile(
        id="granite_stones",
        name="Granite, Marble & Stones",
        core_terms=(
            "granite and marble",
            "italian marble",
            "quartz stone",
            "natural stone",
            "granite slabs",
        ),
        brands=(
            "Classic Marble Company",
            "Nitco",
            "Q-Stone",
            "KalingaStone",
            "R.K. Marble",
            "Caesarstone",
            "Stonex",
        ),
        luxury_proxies=(
            "marble gallery",
            "imported marble showroom",
            "luxury stone studio",
            "experience centre",
        ),
        wholesale_proxies=(
            "granite yard",
            "stone factory",
            "wholesale slab supplier",
            "granite exporter",
        ),
    ),
}


STATE_CITIES: dict[str, dict[str, list[str]]] = {
    "Karnataka": {
        "tier1": ["Bengaluru"],
        "tier2": ["Mysuru", "Mangaluru", "Hubballi-Dharwad", "Belagavi", "Kalaburagi"],
        "tier3": [
            "Tumakuru",
            "Shivamogga",
            "Davanagere",
            "Ballari",
            "Udupi",
            "Hassan",
            "Vijayapura",
            "Mandya",
            "Hosapete",
            "Chikkamagaluru",
        ],
    },
    "Maharashtra": {
        "tier1": ["Mumbai", "Pune"],
        "tier2": ["Nagpur", "Nashik", "Chhatrapati Sambhajinagar", "Thane", "Kolhapur"],
        "tier3": ["Solapur", "Sangli", "Satara", "Amravati", "Jalgaon", "Latur"],
    },
    "Tamil Nadu": {
        "tier1": ["Chennai"],
        "tier2": ["Coimbatore", "Madurai", "Tiruchirappalli", "Salem"],
        "tier3": ["Erode", "Tiruppur", "Vellore", "Thoothukudi", "Thanjavur", "Hosur"],
    },
    "Telangana": {
        "tier1": ["Hyderabad"],
        "tier2": ["Warangal", "Nizamabad"],
        "tier3": ["Karimnagar", "Khammam", "Mahbubnagar", "Nalgonda"],
    },
    "Gujarat": {
        "tier1": ["Ahmedabad"],
        "tier2": ["Surat", "Vadodara", "Rajkot"],
        "tier3": ["Morbi", "Bhavnagar", "Jamnagar", "Gandhidham", "Anand", "Vapi"],
    },
    "Kerala": {
        "tier1": [],
        "tier2": ["Kochi", "Thiruvananthapuram", "Kozhikode", "Thrissur"],
        "tier3": ["Kollam", "Kannur", "Kottayam", "Palakkad", "Malappuram"],
    },
    "Delhi NCR": {
        "tier1": ["New Delhi", "Gurugram", "Noida"],
        "tier2": ["Faridabad", "Ghaziabad"],
        "tier3": ["Greater Noida", "Sonipat", "Panipat"],
    },
}


# Famous trade hubs / market clusters keyed by (state_lower, vertical_id)
TRADE_HUBS: dict[tuple[str, str], list[dict[str, str]]] = {
    ("karnataka", "plywood_veneer_laminates"): [
        {"hub": "Timber Yard Mysore Road", "city": "Bengaluru", "note": "Primary plywood, timber & veneer hub"},
        {"hub": "Yeshwanthpur Timber Market", "city": "Bengaluru", "note": "Wholesale laminate & ply depots"},
        {"hub": "Hennur & Banaswadi", "city": "Bengaluru", "note": "Architectural veneer & interior studios"},
        {"hub": "Peenya Industrial Area", "city": "Bengaluru", "note": "Bulk board & modular suppliers"},
        {"hub": "Bannimantap", "city": "Mysuru", "note": "Regional timber & plywood cluster"},
        {"hub": "Baikampady", "city": "Mangaluru", "note": "Coastal timber & marine ply hub"},
        {"hub": "Gokul Road", "city": "Hubballi-Dharwad", "note": "North Karnataka building supply hub"},
    ],
    ("karnataka", "tiles_sanitary"): [
        {"hub": "Banaswadi & Horamavu", "city": "Bengaluru", "note": "Large flagship tile & bath showrooms"},
        {"hub": "Indiranagar 100 Feet Road", "city": "Bengaluru", "note": "Luxury sanitaryware experience centres"},
        {"hub": "Jayanagar & JP Nagar", "city": "Bengaluru", "note": "High-ticket multi-brand tile galleries"},
        {"hub": "Bommasandra & Hosur Road", "city": "Bengaluru", "note": "Large format slab & wholesale depots"},
        {"hub": "Sarjapur Road", "city": "Bengaluru", "note": "Premium bath & tile studios"},
        {"hub": "Kuvempunagar", "city": "Mysuru", "note": "Retail & project sanitary showrooms"},
        {"hub": "Kankanady & Falnir", "city": "Mangaluru", "note": "Coastal luxury tile showrooms"},
        {"hub": "PB Road & Vidyanagar", "city": "Hubballi-Dharwad", "note": "Regional tile & bath distributors"},
    ],
    ("karnataka", "hardware"): [
        {"hub": "SP Road & Nagarthpet", "city": "Bengaluru", "note": "Historic wholesale hardware market"},
        {"hub": "Jayanagar & Koramangala", "city": "Bengaluru", "note": "Architectural Hettich/Hafele studios"},
        {"hub": "Peenya Industrial Area", "city": "Bengaluru", "note": "Industrial & bulk architectural hardware"},
        {"hub": "Mysore Road & Rajajinagar", "city": "Bengaluru", "note": "Modular kitchen & door fitting dealers"},
        {"hub": "Devaraja Mohalla", "city": "Mysuru", "note": "Wholesale hardware cluster"},
        {"hub": "Hampankatta", "city": "Mangaluru", "note": "Commercial hardware hub"},
    ],
    ("karnataka", "electrical_lighting"): [
        {"hub": "BVK Iyengar Road & Chickpet", "city": "Bengaluru", "note": "Major electrical & lighting trade market"},
        {"hub": "Indiranagar & Lavelle Road", "city": "Bengaluru", "note": "Luxury architectural lighting studios"},
        {"hub": "Whitefield & Mahadevapura", "city": "Bengaluru", "note": "Smart automation & project lighting"},
        {"hub": "Sayyaji Rao Road", "city": "Mysuru", "note": "Electrical & lighting wholesale hub"},
        {"hub": "Bunder & KS Rao Road", "city": "Mangaluru", "note": "Electrical distribution cluster"},
    ],
    ("karnataka", "granite_stones"): [
        {"hub": "Jigani Industrial Area", "city": "Bengaluru", "note": "Flagship granite & Italian marble hub"},
        {"hub": "Bannerghatta Road", "city": "Bengaluru", "note": "Imported marble & quartz galleries"},
        {"hub": "Bommasandra", "city": "Bengaluru", "note": "Stone processing & slab yards"},
        {"hub": "Kanakapura Road", "city": "Bengaluru", "note": "Granite & natural stone stockyards"},
        {"hub": "Kolar & Hoskote Belt", "city": "Bengaluru", "note": "Granite quarry & export yards"},
        {"hub": "Hinkal & Ring Road", "city": "Mysuru", "note": "Granite & marble slab yards"},
        {"hub": "Udyambag", "city": "Belagavi", "note": "North Karnataka stone & tile hub"},
    ],
    ("maharashtra", "tiles_sanitary"): [
        {"hub": "Lower Parel & Worli", "city": "Mumbai", "note": "Ultra-luxury bath & tile experience centres"},
        {"hub": "Andheri West Link Road", "city": "Mumbai", "note": "Designer tiles & sanitaryware studios"},
        {"hub": "Timber Market & Bhawani Peth", "city": "Pune", "note": "Wholesale building material hub"},
        {"hub": "Baner & Kharadi", "city": "Pune", "note": "Flagship showroom corridor"},
    ],
    ("maharashtra", "plywood_veneer_laminates"): [
        {"hub": "Timber Market Bhawani Peth", "city": "Pune", "note": "Famous plywood & veneer wholesale market"},
        {"hub": "Saki Naka & Andheri", "city": "Mumbai", "note": "Architectural laminate & veneer hub"},
        {"hub": "Kalyan Bhiwandi Road", "city": "Thane", "note": "Timber & plywood godown belt"},
    ],
    ("gujarat", "tiles_sanitary"): [
        {"hub": "8A National Highway", "city": "Morbi", "note": "India's ceramic & vitrified tile capital"},
        {"hub": "SG Highway & Sindhu Bhavan", "city": "Ahmedabad", "note": "Luxury tile & sanitary studios"},
        {"hub": "Udhna & Piplod", "city": "Surat", "note": "High-volume tile & bath dealers"},
    ],
    ("telangana", "tiles_sanitary"): [
        {"hub": "Jubilee Hills & Banjara Hills", "city": "Hyderabad", "note": "Flagship luxury bath & tile studios"},
        {"hub": "Goshamahal & Troop Bazaar", "city": "Hyderabad", "note": "Wholesale sanitaryware & hardware hub"},
        {"hub": "Kukatpally & Madhapur", "city": "Hyderabad", "note": "Multi-brand showroom cluster"},
    ],
    ("telangana", "plywood_veneer_laminates"): [
        {"hub": "Nampally & Goshamahal", "city": "Hyderabad", "note": "Timber, plywood & laminate hub"},
        {"hub": "Sanathnagar & Balanagar", "city": "Hyderabad", "note": "Wholesale ply & veneer depots"},
    ],
    ("tamil nadu", "tiles_sanitary"): [
        {"hub": "Teynampet & Alwarpet", "city": "Chennai", "note": "Luxury bath & tile experience centres"},
        {"hub": "Avinashi Road", "city": "Coimbatore", "note": "Flagship building material showrooms"},
    ],
    ("delhi ncr", "tiles_sanitary"): [
        {"hub": "MG Road Sultanpur", "city": "New Delhi", "note": "Flagship luxury bath, stone & lighting corridor"},
        {"hub": "Kirti Nagar", "city": "New Delhi", "note": "India's largest furniture, veneer & interior hub"},
        {"hub": "Chawri Bazar", "city": "New Delhi", "note": "Historic wholesale sanitary & hardware market"},
    ],
}
