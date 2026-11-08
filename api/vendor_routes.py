from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, HTTPException, status
from pydantic import BaseModel
from api.cache import data_cache

router = APIRouter(prefix="/vendors", tags=["Vendors"])

VENDOR_DIRECTORY = {
    33: ("Aura Fine Jewelry", "Elena Rostova", "elena@aurajewelry.com", "+1 415 882 1042", "Jewelry & Luxury"),
    34: ("Kashmir Heritage Crafts", "Tariq Mir", "tariq@kashmircrafts.in", "+91 98112 34567", "Fashion & Apparel"),
    35: ("Nordic Home & Living", "Astrid Lindgren", "astrid@nordichome.se", "+46 8 123 4567", "Home & Living"),
    36: ("Artisan Leatherworks", "Marco Rossi", "marco@artisanleather.it", "+39 06 698 12345", "Accessories"),
    37: ("Silk & Velvet Atelier", "Sophie Dubois", "sophie@silkvelvet.fr", "+33 1 42 68 55 00", "Fashion & Apparel"),
    38: ("Botanical Elixirs", "Liam O'Connor", "liam@botanicalelixirs.ie", "+353 1 496 0123", "Beauty & Wellness"),
    39: ("Kyoto Ceramic Studio", "Kenji Sato", "kenji@kyotoceramics.jp", "+81 75 531 1234", "Home & Living"),
    40: ("Highland Woolens", "Fiona MacLeod", "fiona@highlandwool.co.uk", "+44 131 556 7890", "Fashion & Apparel"),
    41: ("Pure Gourmet Spices", "Devan Nair", "devan@puregourmet.in", "+91 484 235 6789", "Gourmet & Beverage"),
    42: ("Lumina Tech Accessories", "Chloe Chen", "chloe@luminatech.tw", "+886 2 2700 1234", "Consumer Electronics"),
    43: ("Valletta Fragrance House", "Matteo Camilleri", "matteo@vallettafragrance.com", "+356 2122 3456", "Fragrance & Care"),
    45: ("Alps Pure Botanicals", "Hans Meier", "hans@alpsbotanicals.ch", "+41 22 731 1234", "Beauty & Wellness"),
    46: ("Zenith Smart Gear", "Alex Vance", "alex@zenithsmart.com", "+1 206 555 0192", "Consumer Electronics"),
    47: ("Epicurean Reserve", "Isabella Santos", "isabella@epicureanreserve.pt", "+351 21 342 5678", "Gourmet & Beverage"),
}


class VendorItem(BaseModel):
    vendor_id: int
    business_name: str
    owner_name: str
    email: str
    phone: str
    category: str
    status: str = "active"


def get_vendor_record(v_id: int) -> Dict[str, Any]:
    if v_id in VENDOR_DIRECTORY:
        b_name, o_name, email, phone, cat = VENDOR_DIRECTORY[v_id]
    else:
        b_name, o_name, email, phone, cat = (f"Vendor #{v_id}", f"Partner {v_id}", f"vendor{v_id}@shopsense.com", "+1 555 0199", "General")
    return {
        "vendor_id": v_id,
        "business_name": b_name,
        "owner_name": o_name,
        "email": email,
        "phone": phone,
        "category": cat,
        "status": "active"
    }


@router.get("", response_model=List[VendorItem])
def list_vendors(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    """
    Returns list of marketplace vendors with optional filtering.
    """
    data_cache.ensure_loaded()
    all_vids = list(VENDOR_DIRECTORY.keys())
    if not data_cache.df_products.empty and "vendor_id" in data_cache.df_products.columns:
        for vid in data_cache.df_products["vendor_id"].dropna().unique():
            if int(vid) not in all_vids:
                all_vids.append(int(vid))

    vendors = [get_vendor_record(vid) for vid in all_vids]

    if category and category.lower() != "all":
        vendors = [v for v in vendors if v["category"].lower() == category.lower()]
    if status and status.lower() != "all":
        vendors = [v for v in vendors if v["status"].lower() == status.lower()]
    if search:
        s = search.lower().strip()
        vendors = [v for v in vendors if s in v["business_name"].lower() or s in v["owner_name"].lower() or s in v["email"].lower()]

    return [VendorItem(**v) for v in vendors]


@router.get("/{vendor_id}", response_model=VendorItem)
def get_vendor(vendor_id: int):
    """
    Returns single vendor by ID.
    """
    return VendorItem(**get_vendor_record(vendor_id))

