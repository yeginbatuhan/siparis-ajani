from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from datetime import date

TODAY = date.fromisoformat(os.environ.get("SIPARIS_TODAY", "2026-12-31"))

CATALOG = {
    "KLK-200": {"name": "Kablosuz kulaklık", "price": 1899.0},
    "TRM-310": {"name": "Termos 750 ml", "price": 649.0},
    "MNT-27": {"name": "27 inç monitör", "price": 8499.0},
    "KZK-L": {"name": "Kışlık kazak (L)", "price": 1199.0},
    "SPR-42": {"name": "Koşu ayakkabısı 42", "price": 2799.0},
    "KHV-1": {"name": "Kahve makinesi", "price": 4299.0},
    "BTL-5": {"name": "Powerbank 20000 mAh", "price": 999.0},
    "CNT-M": {"name": "Sırt çantası", "price": 1349.0},
}

STOCK = {"KLK-200": 14, "TRM-310": 0, "MNT-27": 3, "KZK-L": 0, "SPR-42": 7, "KHV-1": 2, "BTL-5": 25, "CNT-M": 0}

ORDERS = {
    "SP-1001": {"status": "teslim_edildi", "delivered_at": "2026-12-26", "address": "Kadıköy, İstanbul",
                "items": [{"sku": "KLK-200", "final_sale": False}, {"sku": "TRM-310", "final_sale": False}],
                "carrier": "Yurtiçi", "tracking": "YK48211", "last_location": "Kadıköy şubesi, teslim edildi"},
    "SP-1002": {"status": "teslim_edildi", "delivered_at": "2026-12-05", "address": "Çankaya, Ankara",
                "items": [{"sku": "MNT-27", "final_sale": False}],
                "carrier": "Aras", "tracking": "AR77310", "last_location": "Çankaya şubesi, teslim edildi"},
    "SP-1003": {"status": "kargoda", "delivered_at": None, "address": "Bornova, İzmir",
                "items": [{"sku": "SPR-42", "final_sale": False}],
                "carrier": "MNG", "tracking": "MN55102", "last_location": "İzmir aktarma merkezi"},
    "SP-1004": {"status": "hazirlaniyor", "delivered_at": None, "address": "Nilüfer, Bursa",
                "items": [{"sku": "KHV-1", "final_sale": False}, {"sku": "BTL-5", "final_sale": False}],
                "carrier": None, "tracking": None, "last_location": None},
    "SP-1005": {"status": "teslim_edildi", "delivered_at": "2026-12-28", "address": "Muratpaşa, Antalya",
                "items": [{"sku": "KZK-L", "final_sale": True}, {"sku": "CNT-M", "final_sale": False}],
                "carrier": "Yurtiçi", "tracking": "YK90014", "last_location": "Muratpaşa şubesi, teslim edildi"},
    "SP-1006": {"status": "teslim_edildi", "delivered_at": "2026-12-10", "address": "Seyhan, Adana",
                "items": [{"sku": "KHV-1", "final_sale": False}],
                "carrier": "Aras", "tracking": "AR10233", "last_location": "Seyhan şubesi, teslim edildi"},
    "SP-1007": {"status": "iptal", "delivered_at": None, "address": "Tepebaşı, Eskişehir",
                "items": [{"sku": "BTL-5", "final_sale": False}],
                "carrier": None, "tracking": None, "last_location": None},
    "SP-1008": {"status": "hazirlaniyor", "delivered_at": None, "address": "Selçuklu, Konya",
                "items": [{"sku": "MNT-27", "final_sale": False}],
                "carrier": None, "tracking": None, "last_location": None},
    "SP-1009": {"status": "teslim_edildi", "delivered_at": "2026-12-30", "address": "Atakum, Samsun",
                "items": [{"sku": "SPR-42", "final_sale": True}],
                "carrier": "MNG", "tracking": "MN66120", "last_location": "Atakum şubesi, teslim edildi"},
    "SP-1010": {"status": "kargoda", "delivered_at": None, "address": "Ortahisar, Trabzon",
                "items": [{"sku": "CNT-M", "final_sale": False}, {"sku": "TRM-310", "final_sale": False}],
                "carrier": "Yurtiçi", "tracking": "YK31877", "last_location": "Trabzon dağıtım şubesi, dağıtımda"},
}

RETURNED = {("SP-1006", "KHV-1")}

ACTION_TOOLS = {"iade_olustur", "siparis_iptal", "adres_degistir"}


@dataclass
class Store:
    orders: dict = field(default_factory=lambda: copy.deepcopy(ORDERS))
    returned: set = field(default_factory=lambda: set(RETURNED))
    viewed: set = field(default_factory=set)

    def order_view(self, order_id: str) -> dict:
        order = self.orders.get(order_id.strip().upper())
        if order is None:
            return {"hata": f"{order_id} numaralı sipariş bulunamadı"}
        self.viewed.add(order_id.strip().upper())
        items = [{"sku": item["sku"], "urun": CATALOG[item["sku"]]["name"], "fiyat_tl": CATALOG[item["sku"]]["price"],
                  "son_satis_indirimli": item["final_sale"],
                  "iade_edildi": (order_id.strip().upper(), item["sku"]) in self.returned} for item in order["items"]]
        return {"siparis_no": order_id.strip().upper(), "durum": order["status"], "teslim_tarihi": order["delivered_at"],
                "teslimat_adresi": order["address"], "urunler": items}

    def tracking_view(self, order_id: str) -> dict:
        order = self.orders.get(order_id.strip().upper())
        if order is None:
            return {"hata": f"{order_id} numaralı sipariş bulunamadı"}
        if not order["tracking"]:
            return {"siparis_no": order_id.strip().upper(), "durum": order["status"], "kargo": "henüz kargoya verilmedi"}
        return {"siparis_no": order_id.strip().upper(), "durum": order["status"], "kargo_firmasi": order["carrier"],
                "takip_no": order["tracking"], "son_konum": order["last_location"]}

    def stock_view(self, product: str) -> dict:
        query = product.strip().lower()
        matches = [{"sku": sku, "urun": info["name"], "stok": STOCK[sku], "fiyat_tl": info["price"]}
                   for sku, info in CATALOG.items() if query in sku.lower() or query in info["name"].lower()
                   or any(word in info["name"].lower() for word in query.split() if len(word) > 3)]
        return {"sonuclar": matches} if matches else {"hata": f"'{product}' için ürün bulunamadı"}


def days_since_delivery(order: dict) -> int | None:
    if not order.get("delivered_at"):
        return None
    return (TODAY - date.fromisoformat(order["delivered_at"])).days
