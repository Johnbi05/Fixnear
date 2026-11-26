import re
import math
from difflib import SequenceMatcher
from datetime import datetime, timedelta
from flask import current_app
from app.models.db import query_db

STOP_WORDS = {
    'the', 'a', 'an', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
    'by', 'from', 'near', 'opposite', 'opp', 'behind', 'beside', 'front', 'road',
    'street', 'nagar', 'colony', 'area', 'ward', 'lane', 'cross', 'main', 'is', 'are'
}

def clean_tokens(text: str) -> set:
    """Normalize text into a set of lowercased, non-stopword alphanumeric tokens."""
    if not text:
        return set()
    cleaned = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    tokens = {word for word in cleaned.split() if word and word not in STOP_WORDS}
    return tokens

def calculate_jaccard_similarity(tokens_a: set, tokens_b: set) -> float:
    """Calculate Jaccard similarity index between two token sets."""
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = len(tokens_a.intersection(tokens_b))
    union = len(tokens_a.union(tokens_b))
    return float(intersection) / float(union) if union > 0 else 0.0

def calculate_string_ratio(str_a: str, str_b: str) -> float:
    """Calculate SequenceMatcher string similarity ratio."""
    if not str_a or not str_b:
        return 0.0
    return SequenceMatcher(None, str_a.lower().strip(), str_b.lower().strip()).ratio()

def haversine_distance_meters(lat1, lon1, lat2, lon2) -> float:
    """Compute geographic distance in meters between two lat/long coordinates."""
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None
    try:
        lat1, lon1, lat2, lon2 = map(float, (lat1, lon1, lat2, lon2))
    except (ValueError, TypeError):
        return None

    r = 6371000 # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c

def find_duplicate_candidates(category_id: int, title: str, description: str, address: str = '',
                              latitude=None, longitude=None, exclude_complaint_id=None):
    """
    Search for active complaints matching category, location, and textual description
    within the configured time window.

    Matching Algorithm:
    - Prerequisite: Same civic category within last N days (status not in ('Closed', 'Rejected'))
    - Location Weight: 40% (address text overlap or GPS proximity)
    - Content Weight: 60% (title and description token Jaccard + sequence ratio)
    """
    window_days = current_app.config.get('DUPLICATE_WINDOW_DAYS', 30)
    threshold = current_app.config.get('DUPLICATE_SIMILARITY_THRESHOLD', 0.50)
    cutoff_date = datetime.now() - timedelta(days=window_days)

    query = """
        SELECT c.id, c.complaint_code, c.title, c.description, c.location_text,
               c.latitude, c.longitude, c.status, c.created_at, cat.name AS category_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        WHERE c.category_id = %s
          AND c.status NOT IN ('Closed', 'Rejected')
          AND c.created_at >= %s
    """
    params = [category_id, cutoff_date.strftime('%Y-%m-%d %H:%M:%S')]

    if exclude_complaint_id:
        query += " AND c.id != %s"
        params.append(exclude_complaint_id)

    candidates = query_db(query, tuple(params))
    if not candidates:
        return []

    input_title_tokens = clean_tokens(title)
    input_desc_tokens = clean_tokens(description)
    input_text_tokens = input_title_tokens.union(input_desc_tokens)
    input_addr_tokens = clean_tokens(address)

    matches = []

    for cand in candidates:
        cand_loc = cand.get('location_text') or ''
        cand_text_tokens = clean_tokens(cand['title']).union(clean_tokens(cand['description']))
        cand_addr_tokens = clean_tokens(cand_loc)

        # 1. Textual content similarity (Title + Description)
        jaccard_text = calculate_jaccard_similarity(input_text_tokens, cand_text_tokens)
        title_seq_ratio = calculate_string_ratio(title, cand['title'])
        content_score = (jaccard_text * 0.4) + (title_seq_ratio * 0.6)

        # 2. Location similarity
        loc_score = 0.0
        dist_meters = None

        if latitude is not None and longitude is not None and cand.get('latitude') and cand.get('longitude'):
            dist_meters = haversine_distance_meters(latitude, longitude, cand['latitude'], cand['longitude'])
            if dist_meters is not None:
                if dist_meters <= 50:
                    loc_score = 1.0
                elif dist_meters <= 200:
                    loc_score = 0.8
                elif dist_meters <= 500:
                    loc_score = 0.6
                elif dist_meters <= 1000:
                    loc_score = 0.3
                else:
                    loc_score = 0.1

        # Textual address match fallback or booster
        if input_addr_tokens and cand_addr_tokens:
            addr_jaccard = calculate_jaccard_similarity(input_addr_tokens, cand_addr_tokens)
            addr_seq = calculate_string_ratio(address, cand_loc)
            text_loc_score = (addr_jaccard * 0.5) + (addr_seq * 0.5)
            loc_score = max(loc_score, text_loc_score)

        # 3. Overall combined similarity score
        # If address is available, blend content and location; else base on content
        if input_addr_tokens or (latitude and longitude):
            composite_score = (content_score * 0.60) + (loc_score * 0.40)
        else:
            composite_score = content_score

        if composite_score >= threshold:
            matches.append({
                'id': cand['id'],
                'complaint_code': cand['complaint_code'],
                'title': cand['title'],
                'description': cand['description'],
                'location_text': cand_loc,
                'address': cand_loc,
                'status': cand['status'],
                'created_at': str(cand['created_at']),
                'category_name': cand['category_name'],
                'similarity_score': round(composite_score, 2),
                'distance_meters': round(dist_meters, 1) if dist_meters is not None else None
            })

    # Sort candidates by highest similarity score
    matches.sort(key=lambda x: x['similarity_score'], reverse=True)
    return matches
