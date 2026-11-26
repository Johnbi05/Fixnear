import pytest
import time
from app import create_app
from config import Config
from app.routes.complaint_routes import _public_track_rate_limits

@pytest.fixture
def client():
    app = create_app(Config)
    app.config['TESTING'] = True
    _public_track_rate_limits.clear()
    with app.test_client() as client:
        yield client

def test_known_code_returns_safe_fields_only(client):
    """Verify that known complaint code returns 200 with strictly privacy-safe fields."""
    res = client.get('/api/public/track/FN-2026-00001')
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert 'Complaint tracking details loaded' in data['message']

    complaint = data['data']['complaint']
    assert complaint['complaint_code'] == 'FN-2026-00001'
    assert 'title' in complaint
    assert 'description' in complaint
    assert 'category' in complaint
    assert 'status' in complaint
    assert 'timeline' in complaint
    assert len(complaint['timeline']) > 0

    # Privacy verification: sensitive PII fields must NEVER be returned
    sensitive_keys = [
        'citizen_name', 'citizen_email', 'citizen_phone', 'user_id', 'citizen_id',
        'assigned_staff_name', 'assigned_staff_id', 'staff_department',
        'admin_remarks', 'duplicate_of', 'duplicate_notes'
    ]
    for key in sensitive_keys:
        assert key not in complaint, f"PII leak: {key} should not be in public complaint data"
        assert key not in data['data'], f"PII leak: {key} should not be in response data"

def test_unknown_code_returns_404(client):
    """Verify that an unknown complaint code returns 404 with exact helpful message."""
    res = client.get('/api/public/track/FN-2026-99999')
    assert res.status_code == 404
    data = res.get_json()
    assert data['success'] is False
    assert 'could not find this code' in data['message'].lower() or 'no complaint found' in data['message'].lower()

def test_normalization_variations(client):
    """Verify tolerant lookup: lowercase, unpadded, 4-digit, and padded 5-digit all resolve."""
    variations = [
        ('FN-2026-00002', 'FN-2026-00002'),
        ('fn-2026-00002', 'FN-2026-00002'),
        ('FN-2026-0002', 'FN-2026-00002'),
        ('fn-2026-2', 'FN-2026-00002'),
    ]
    for input_code, expected_code in variations:
        res = client.get(f'/api/public/track/{input_code}')
        assert res.status_code == 200, f"Failed resolving variation '{input_code}'"
        data = res.get_json()
        assert data['data']['complaint_code'] == expected_code

def test_both_route_aliases_work(client):
    """Verify both /api/public/track/<code> and /api/complaints/track/<code> work identically."""
    res1 = client.get('/api/public/track/FN-2026-00003')
    res2 = client.get('/api/complaints/track/FN-2026-00003')
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.get_json()['data']['complaint_code'] == res2.get_json()['data']['complaint_code']

def test_rate_limiting_enforcement(client):
    """Verify that public tracking rate limit triggers 429 after 30 requests within 1 minute."""
    _public_track_rate_limits.clear()
    ip_headers = {'X-Forwarded-For': '198.51.100.42'}

    # First 30 requests should succeed (200 or 404)
    for _ in range(30):
        res = client.get('/api/public/track/FN-2026-00001', headers=ip_headers)
        assert res.status_code == 200

    # 31st request should be rejected with 429 Too Many Requests
    res_limited = client.get('/api/public/track/FN-2026-00001', headers=ip_headers)
    assert res_limited.status_code == 429
    data = res_limited.get_json()
    assert data['success'] is False
    assert 'Rate limit exceeded' in data['message']

