"""
Firestore database service layer for Karnataka Agro Trades.
Provides CRUD helpers mapping to Firestore collections.
"""
import time
from typing import List, Optional, Dict, Any
from firebase_config import get_firestore, is_firebase_active

def get_db():
    return get_firestore()

# --- Users Collection ---
def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc = db.collection("users").document(email.lower().strip()).get()
    if doc.exists:
        return doc.to_dict()
    return None

def create_or_update_user(email: str, data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    clean_email = email.lower().strip()
    data["email"] = clean_email
    if "updated_at" not in data:
        data["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    db.collection("users").document(clean_email).set(data, merge=True)
    return data

def list_users(role: Optional[str] = None) -> List[Dict[str, Any]]:
    try:
        db = get_db()
        if not db:
            return []
        coll = db.collection("users")
        if role:
            docs = coll.where("role", "==", role).stream()
        else:
            docs = coll.stream()
        return [d.to_dict() for d in docs]
    except Exception as e:
        print(f"[Firestore list_users error]: {e}")
        return []

def delete_user(email: str) -> bool:
    try:
        db = get_db()
        if not db:
            return False
        db.collection("users").document(email.lower().strip()).delete()
        return True
    except Exception as e:
        print(f"[Firestore delete_user error]: {e}")
        return False

# --- Listings Collection (Crops, Fruits, Vegetables) ---
def create_listing(data: Dict[str, Any]) -> Dict[str, Any]:
    try:
        db = get_db()
        if "created_at" not in data:
            data["created_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        doc_ref = db.collection("listings").document()
        data["id"] = doc_ref.id
        doc_ref.set(data)
        return data
    except Exception as e:
        print(f"[Firestore create_listing error]: {e}")
        return data

def list_listings(category: Optional[str] = None) -> List[Dict[str, Any]]:
    try:
        db = get_db()
        if not db:
            return []
        coll = db.collection("listings")
        if category:
            docs = coll.where("category", "==", category).stream()
        else:
            docs = coll.stream()
        
        results = []
        for d in docs:
            item = d.to_dict()
            item["id"] = d.id
            results.append(item)
        return results
    except Exception as e:
        print(f"[Firestore list_listings error]: {e}")
        return []

def get_listing(listing_id: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc = db.collection("listings").document(str(listing_id)).get()
    if doc.exists:
        data = doc.to_dict()
        data["id"] = doc.id
        return data
    return None

def update_listing_image(listing_id: str, image_url: str) -> bool:
    db = get_db()
    if not db:
        return False
    doc_ref = db.collection("listings").document(str(listing_id))
    doc = doc_ref.get()
    if not doc.exists:
        return False
    doc_ref.set({"image_url": image_url}, merge=True)
    return True

def update_listing(listing_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc_ref = db.collection("listings").document(str(listing_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
    doc_ref.set(data, merge=True)
    updated = doc_ref.get().to_dict() or {}
    updated["id"] = doc.id
    return updated

def delete_listing(listing_id: str) -> bool:
    db = get_db()
    if not db:
        return False
    db.collection("listings").document(str(listing_id)).delete()
    return True

# --- Orders Collection ---
def create_order(data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    if "order_date" not in data:
        data["order_date"] = time.strftime("%Y-%m-%d")
    if "status" not in data:
        data["status"] = "Confirmed"
    doc_ref = db.collection("orders").document()
    data["id"] = doc_ref.id
    doc_ref.set(data)
    return data

def list_orders(buyer_id: Optional[str] = None) -> List[Dict[str, Any]]:
    db = get_db()
    if not db:
        return []
    coll = db.collection("orders")
    if buyer_id:
        docs = coll.where("buyer_id", "==", buyer_id).stream()
    else:
        docs = coll.stream()
    
    results = []
    for d in docs:
        item = d.to_dict()
        item["id"] = d.id
        results.append(item)
    return results

def get_order(order_id: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc = db.collection("orders").document(str(order_id)).get()
    if doc.exists:
        data = doc.to_dict() or {}
        data["id"] = doc.id
        return data
    return None

def update_order(order_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc_ref = db.collection("orders").document(str(order_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
    doc_ref.set(data, merge=True)
    updated = doc_ref.get().to_dict() or {}
    updated["id"] = doc.id
    return updated

def delete_order(order_id: str) -> bool:
    db = get_db()
    if not db:
        return False
    db.collection("orders").document(str(order_id)).delete()
    return True


def get_farmer_listings_count(farmer_id: str) -> int:
    """Counts total listings in Firestore owned by farmer_id (case-insensitive)."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return 0
    count = 0
    for d in db.collection("listings").stream():
        data = d.to_dict() or {}
        if (data.get("farmer_id") or "").strip().lower() == clean_email:
            count += 1
    return count


def save_farmer_subscription(data: Dict[str, Any]) -> Dict[str, Any]:
    """Persists or updates an active farmer Trading Pass subscription in Firestore."""
    db = get_db()
    if not db:
        return data
    clean_email = (data.get("farmer_id") or "").strip().lower()
    payload = dict(data)
    payload["farmer_id"] = clean_email
    doc_ref = db.collection("farmer_subscriptions").document()
    payload["firestore_id"] = doc_ref.id
    doc_ref.set(payload)
    return payload


def get_active_farmer_subscription(farmer_id: str, today_str: str) -> Optional[Dict[str, Any]]:
    """Returns the latest active Trading Pass subscription for farmer_id from Firestore."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return None
    matches: List[Dict[str, Any]] = []
    for d in db.collection("farmer_subscriptions").where("farmer_id", "==", clean_email).stream():
        item = d.to_dict() or {}
        if (item.get("status") or "").upper() == "ACTIVE" and (item.get("end_date") or "") >= today_str:
            matches.append(item)
    if not matches:
        return None
    matches.sort(key=lambda x: (str(x.get("end_date") or ""), str(x.get("created_at") or "")), reverse=True)
    return matches[0]

# --- Queries (Contact Us) Collection ---
def create_query(data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    if "created_at" not in data:
        data["created_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    doc_ref = db.collection("queries").document()
    data["id"] = doc_ref.id
    doc_ref.set(data)
    return data

def list_queries() -> List[Dict[str, Any]]:
    db = get_db()
    if not db:
        return []
    docs = db.collection("queries").stream()
    results = []
    for d in docs:
        item = d.to_dict()
        item["id"] = d.id
        results.append(item)
    return results

def get_order(order_id: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc = db.collection("orders").document(str(order_id)).get()
    if doc.exists:
        data = doc.to_dict() or {}
        data["id"] = doc.id
        return data
    return None

def update_order(order_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc_ref = db.collection("orders").document(str(order_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
    doc_ref.set(data, merge=True)
    updated = doc_ref.get().to_dict() or {}
    updated["id"] = doc.id
    return updated

def delete_order(order_id: str) -> bool:
    db = get_db()
    if not db:
        return False
    db.collection("orders").document(str(order_id)).delete()
    return True


def get_farmer_listings_count(farmer_id: str) -> int:
    """Counts total listings in Firestore owned by farmer_id (case-insensitive)."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return 0
    count = 0
    for d in db.collection("listings").stream():
        data = d.to_dict() or {}
        if (data.get("farmer_id") or "").strip().lower() == clean_email:
            count += 1
    return count


def save_farmer_subscription(data: Dict[str, Any]) -> Dict[str, Any]:
    """Persists or updates an active farmer Trading Pass subscription in Firestore."""
    db = get_db()
    if not db:
        return data
    clean_email = (data.get("farmer_id") or "").strip().lower()
    payload = dict(data)
    payload["farmer_id"] = clean_email
    doc_ref = db.collection("farmer_subscriptions").document()
    payload["firestore_id"] = doc_ref.id
    doc_ref.set(payload)
    return payload


def get_active_farmer_subscription(farmer_id: str, today_str: str) -> Optional[Dict[str, Any]]:
    """Returns the latest active Trading Pass subscription for farmer_id from Firestore."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return None
    matches: List[Dict[str, Any]] = []
    for d in db.collection("farmer_subscriptions").where("farmer_id", "==", clean_email).stream():
        item = d.to_dict() or {}
        if (item.get("status") or "").upper() == "ACTIVE" and (item.get("end_date") or "") >= today_str:
            matches.append(item)
    if not matches:
        return None
    matches.sort(key=lambda x: (str(x.get("end_date") or ""), str(x.get("created_at") or "")), reverse=True)
    return matches[0]

# --- Soil Test Requests Collection ---
def create_soil_test(data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    if "request_date" not in data:
        data["request_date"] = time.strftime("%Y-%m-%d")
    if "status" not in data:
        data["status"] = "Pending"
    doc_ref = db.collection("soil_tests").document()
    data["id"] = doc_ref.id
    doc_ref.set(data)
    return data

def list_soil_tests(farmer_id: Optional[str] = None) -> List[Dict[str, Any]]:
    db = get_db()
    if not db:
        return []
    coll = db.collection("soil_tests")
    if farmer_id:
        docs = coll.where("farmer_id", "==", farmer_id).stream()
    else:
        docs = coll.stream()
    results = []
    for d in docs:
        item = d.to_dict()
        item["id"] = d.id
        results.append(item)
    return results

def get_order(order_id: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc = db.collection("orders").document(str(order_id)).get()
    if doc.exists:
        data = doc.to_dict() or {}
        data["id"] = doc.id
        return data
    return None

def update_order(order_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    if not db:
        return None
    doc_ref = db.collection("orders").document(str(order_id))
    doc = doc_ref.get()
    if not doc.exists:
        return None
    doc_ref.set(data, merge=True)
    updated = doc_ref.get().to_dict() or {}
    updated["id"] = doc.id
    return updated

def delete_order(order_id: str) -> bool:
    db = get_db()
    if not db:
        return False
    db.collection("orders").document(str(order_id)).delete()
    return True


def get_farmer_listings_count(farmer_id: str) -> int:
    """Counts total listings in Firestore owned by farmer_id (case-insensitive)."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return 0
    count = 0
    for d in db.collection("listings").stream():
        data = d.to_dict() or {}
        if (data.get("farmer_id") or "").strip().lower() == clean_email:
            count += 1
    return count


def save_farmer_subscription(data: Dict[str, Any]) -> Dict[str, Any]:
    """Persists or updates an active farmer Trading Pass subscription in Firestore."""
    db = get_db()
    if not db:
        return data
    clean_email = (data.get("farmer_id") or "").strip().lower()
    payload = dict(data)
    payload["farmer_id"] = clean_email
    doc_ref = db.collection("farmer_subscriptions").document()
    payload["firestore_id"] = doc_ref.id
    doc_ref.set(payload)
    return payload


def get_active_farmer_subscription(farmer_id: str, today_str: str) -> Optional[Dict[str, Any]]:
    """Returns the latest active Trading Pass subscription for farmer_id from Firestore."""
    db = get_db()
    clean_email = (farmer_id or "").strip().lower()
    if not db or not clean_email:
        return None
    matches: List[Dict[str, Any]] = []
    for d in db.collection("farmer_subscriptions").where("farmer_id", "==", clean_email).stream():
        item = d.to_dict() or {}
        if (item.get("status") or "").upper() == "ACTIVE" and (item.get("end_date") or "") >= today_str:
            matches.append(item)
    if not matches:
        return None
    matches.sort(key=lambda x: (str(x.get("end_date") or ""), str(x.get("created_at") or "")), reverse=True)
    return matches[0]
