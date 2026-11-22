import pytest
import json
from datetime import datetime, timedelta
from app.models import Debit


class TestDebitsEndpoints:
    """Test suite for debits endpoints."""

    def test_get_all_debits_empty(self, client):
        """Test getting all debits when none exist - paginated response with required dates."""
        from datetime import date
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert 'data' in data
        assert 'page' in data
        assert 'size' in data
        assert 'total' in data
        assert isinstance(data['data'], list)
        assert len(data['data']) == 0
        assert data['page'] == 0
        assert data['size'] == 10
        assert data['total'] == 0

    def test_create_debit_valid(self, client, category, place):
        """Test creating a debit with valid data."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'amount': 50.00,
            'observations': 'Weekly groceries at the supermarket',
            'expensed_at': date.today().isoformat(),
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['amount'] == 50.00
        assert data['category']['id'] == category.id
        assert data['place']['id'] == place.id
        assert 'id' in data
        assert 'expensed_at' in data

    def test_create_debit_defaults_method_to_debit(self, client, category):
        """Test that method defaults to 'debit' when not provided."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'amount': 12.00,
            'expensed_at': date.today().isoformat(),
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        assert json.loads(response.data)['method'] == 'debit'

    def test_create_debit_minimal(self, client, category, place):
        """Test creating a debit with minimal required data."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'amount': 25.50,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['amount'] == 25.50

    def test_create_debit_missing_category_id(self, client, place):
        """Test creating a debit without category_id."""
        payload = {
            'place_id': place.id,
            'amount': 50.00
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'errors' in data
        assert 'category_id' in data['errors']

    def test_create_debit_without_place_id(self, client, category):
        """Test creating a debit without place_id (place_id is now optional)."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'amount': 50.00,
            'observations': 'No place specified',
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['amount'] == 50.00
        assert data['place_id'] is None
        assert data['place'] is None

    def test_create_debit_missing_amount(self, client, category, place):
        """Test creating a debit without amount."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'errors' in data
        assert 'amount' in data['errors']

    def test_create_debit_negative_amount(self, client, category, place):
        """Test creating a debit with negative amount."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'amount': -50.00,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'errors' in data
        assert 'amount' in data['errors']

    def test_create_debit_zero_amount(self, client, category, place):
        """Test creating a debit with zero amount."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'amount': 0,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'errors' in data

    def test_create_debit_invalid_category_id(self, client, place):
        """Test creating a debit with non-existent category."""
        from datetime import date
        payload = {
            'category_id': 9999,
            'place_id': place.id,
            'amount': 50.00,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 404

    def test_create_debit_invalid_place_id(self, client, category):
        """Test creating a debit with non-existent place."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': 9999,
            'amount': 50.00,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 404

    def test_create_debit_with_date(self, client, category, place):
        """Test creating a debit with custom date."""
        from datetime import date
        today = date.today().isoformat()
        payload = {
            'category_id': category.id,
            'place_id': place.id,
            'amount': 50.00,
            'expensed_at': today
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['amount'] == 50.00

    def test_create_debit_with_null_place_id(self, client, category):
        """Test creating a debit with explicit null place_id."""
        from datetime import date
        payload = {
            'category_id': category.id,
            'place_id': None,
            'amount': 50.00,
            'expensed_at': date.today().isoformat()
        }
        response = client.post(
            '/debits',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['place_id'] is None
        assert data['place'] is None

    def test_get_debit_by_id(self, client, debit_with_relationships):
        """Test getting a debit by ID."""
        response = client.get(f'/debits/{debit_with_relationships.id}')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == debit_with_relationships.id
        assert data['amount'] == debit_with_relationships.amount

    def test_get_debit_not_found(self, client):
        """Test getting a non-existent debit."""
        response = client.get('/debits/9999')
        assert response.status_code == 404

    def test_update_debit_amount(self, client, debit_with_relationships):
        """Test updating a debit amount."""
        payload = {'amount': 75.50}
        response = client.put(
            f'/debits/{debit_with_relationships.id}',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['amount'] == 75.50

    def test_update_debit_invalid_amount(self, client, debit_with_relationships):
        """Test updating a debit with invalid amount."""
        payload = {'amount': -10.00}
        response = client.put(
            f'/debits/{debit_with_relationships.id}',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 422

    def test_update_debit_set_place_id_to_null(self, client, debit_with_relationships):
        """Test updating a debit to set place_id to null."""
        payload = {'place_id': None}
        response = client.put(
            f'/debits/{debit_with_relationships.id}',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['place_id'] is None
        assert data['place'] is None

    def test_update_debit_not_found(self, client):
        """Test updating a non-existent debit."""
        payload = {'amount': 50.00}
        response = client.put(
            '/debits/9999',
            data=json.dumps(payload),
            content_type='application/json'
        )
        assert response.status_code == 404

    def test_delete_debit(self, client, debit_with_relationships):
        """Test deleting a debit."""
        response = client.delete(f'/debits/{debit_with_relationships.id}')
        assert response.status_code == 204

    def test_delete_debit_not_found(self, client):
        """Test deleting a non-existent debit."""
        response = client.delete('/debits/9999')
        assert response.status_code == 404


class TestDebitsPaginationEndpoints:
    """Test suite for debits pagination endpoints."""

    def test_get_debits_missing_date_parameters(self, client):
        """Test getting debits without required date parameters."""
        response = client.get('/debits?page=0&size=10')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert 'data' in data

    def test_get_debits_missing_from_date(self, client):
        """Test getting debits without from_date."""
        response = client.get('/debits?to_date=2025-06-30&page=0&size=10')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert 'data' in data

    def test_get_debits_missing_to_date(self, client):
        """Test getting debits without to_date."""
        response = client.get('/debits?from_date=2025-06-01&page=0&size=10')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert 'data' in data

    def test_get_debits_with_pagination_default(self, client, debit_factory, category):
        """Test getting debits with default pagination (page=0, size=10)."""
        # Create 15 debits
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(15):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i)
            )
        
        # Query with date range
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['page'] == 0
        assert data['size'] == 10
        assert data['total'] == 15
        assert len(data['data']) == 10

    def test_get_debits_with_pagination_page_1(self, client, debit_factory, category):
        """Test getting debits on page 1."""
        # Create 15 debits
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(15):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i)
            )
        
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=1&size=10')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['page'] == 1
        assert data['size'] == 10
        assert data['total'] == 15
        assert len(data['data']) == 5  # Only 5 items on page 1

    def test_get_debits_with_size_25(self, client, debit_factory, category):
        """Test getting debits with size=25."""
        # Create 50 debits - use same category to avoid unique constraint on name
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(50):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i % 30)
            )
        
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=0&size=25')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['page'] == 0
        assert data['size'] == 25
        assert data['total'] == 50
        assert len(data['data']) == 25

    def test_get_debits_with_size_50(self, client, debit_factory, category):
        """Test getting debits with size=50."""
        # Create 100 debits
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(100):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i % 30)
            )
        
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=0&size=50')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['size'] == 50
        assert len(data['data']) == 50

    def test_get_debits_with_size_100(self, client, debit_factory, category):
        """Test getting debits with size=100."""
        # Create 150 debits
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(150):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i % 30)
            )
        
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 7, 31).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=0&size=100')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['size'] == 100
        assert len(data['data']) == 100

    def test_get_debits_invalid_size(self, client):
        """Test getting debits with invalid size parameter."""
        from datetime import date
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&size=15')  # 15 is not in allowed values
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data or 'errors' in data

    def test_get_debits_invalid_page_negative(self, client):
        """Test getting debits with negative page number."""
        from datetime import date
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=-1')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data or 'errors' in data

    def test_get_debits_invalid_size_too_large(self, client):
        """Test getting debits with size larger than allowed."""
        from datetime import date
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&size=1000')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data or 'errors' in data

    def test_get_debits_with_filter_and_pagination(self, client, debit_factory, category):
        """Test getting debits with filters and pagination."""
        # Use specific dates to isolate this test from others
        from datetime import datetime, date
        specific_date = date(2025, 6, 15)
        current_month_start = specific_date.replace(day=1)
        current_month_end = specific_date.replace(day=30)
        next_month_start = date(2025, 7, 1)
        
        # Create 20 debits in June 2025
        for i in range(20):
            expensed_at = current_month_start + timedelta(days=i)
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=expensed_at
            )
        
        # Create 10 debits in July 2025
        for i in range(10):
            expensed_at = next_month_start + timedelta(days=i)
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=expensed_at
            )
        
        # Filter by June 2025 only (avoid inclusive range issues)
        from_date = current_month_start.isoformat()
        to_date = current_month_end.isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&page=0&size=10')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total'] == 20
        assert data['page'] == 0
        assert len(data['data']) == 10

    def test_get_debits_with_category_filter_and_pagination(self, client, debit_factory, category, category_factory):
        """Test getting debits filtered by category with pagination."""
        # Create a second category with unique name to avoid constraint failure
        other_category = category_factory.create(name='Transport')
        
        # Create 15 debits in first category
        from datetime import datetime, timedelta, date
        base_date = date(2025, 6, 1)
        for i in range(15):
            debit_factory.create(
                category_id=category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=i)
            )
        
        # Create 10 debits in other category
        for i in range(10):
            debit_factory.create(
                category_id=other_category.id,
                amount=float(i + 1),
                expensed_at=base_date + timedelta(days=15 + i)
            )
        
        # Filter by first category
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}&category_id={category.id}&page=0&size=10')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total'] == 15
        assert len(data['data']) == 10

    def test_get_debits_pagination_structure(self, client, debit_factory, category):
        """Test that pagination response has correct structure."""
        from datetime import datetime, date
        debit_factory.create(category_id=category.id, amount=100.00, expensed_at=date(2025, 6, 15))
        
        from_date = date(2025, 6, 1).isoformat()
        to_date = date(2025, 6, 30).isoformat()
        response = client.get(f'/debits?from_date={from_date}&to_date={to_date}')
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Verify structure
        assert isinstance(data, dict)
        assert 'data' in data
        assert 'page' in data
        assert 'size' in data
        assert 'total' in data
        
        # Verify types
        assert isinstance(data['data'], list)
        assert isinstance(data['page'], int)
        assert isinstance(data['size'], int)
        assert isinstance(data['total'], int)

    def test_get_debits_same_date_ordered_by_id_desc(self, client, debit_factory, category):
        """Test that debits sharing expensed_at are ordered by id desc by default."""
        from datetime import date
        ids = [
            debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2025, 6, 15)).id
            for _ in range(5)
        ]

        response = client.get('/debits?from_date=2025-06-01&to_date=2025-06-30')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert [d['id'] for d in data['data']] == sorted(ids, reverse=True)

    def test_get_debits_same_date_ordered_by_id_asc(self, client, debit_factory, category):
        """Test that debits sharing expensed_at are ordered by id asc when sort_order=asc."""
        from datetime import date
        ids = [
            debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2025, 6, 15)).id
            for _ in range(5)
        ]

        response = client.get('/debits?sort_field=expensed_at&sort_order=asc')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert [d['id'] for d in data['data']] == sorted(ids)

    def test_get_debits_pagination_stable_with_ties(self, client, debit_factory, category):
        """Test that paginating over tied sort values returns every debit exactly once."""
        from datetime import date
        ids = {
            debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2025, 6, 15)).id
            for _ in range(15)
        }

        seen = []
        for page in (0, 1):
            response = client.get(f'/debits?sort_field=amount&page={page}&size=10')
            assert response.status_code == 200
            seen += [d['id'] for d in json.loads(response.data)['data']]

        assert len(seen) == 15
        assert set(seen) == ids


class TestMonthlyDebitsEndpoint:
    """Test suite for GET /debits/monthly."""

    def test_get_monthly_debits_returns_only_that_month(self, client, debit_factory, category):
        """Test that only debits within the requested month are returned."""
        from datetime import date
        inside = [
            debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2025, 6, 1)).id,
            debit_factory.create(category_id=category.id, amount=20.0, expensed_at=date(2025, 6, 30)).id,
        ]
        debit_factory.create(category_id=category.id, amount=30.0, expensed_at=date(2025, 5, 31))
        debit_factory.create(category_id=category.id, amount=40.0, expensed_at=date(2025, 7, 1))

        response = client.get('/debits/monthly?year=2025&month=6')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['year'] == 2025
        assert data['month'] == 6
        assert data['total'] == 2
        assert {d['id'] for d in data['data']} == set(inside)

    def test_get_monthly_debits_not_paginated(self, client, debit_factory, category):
        """Test that all debits of the month are returned, beyond the max page size."""
        from datetime import date
        for _ in range(510):
            debit_factory.create(category_id=category.id, amount=1.0, expensed_at=date(2025, 6, 15))

        response = client.get('/debits/monthly?year=2025&month=6')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total'] == 510
        assert len(data['data']) == 510

    def test_get_monthly_debits_december(self, client, debit_factory, category):
        """Test that December includes the 31st and excludes January of the next year."""
        from datetime import date
        dec = debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2025, 12, 31)).id
        debit_factory.create(category_id=category.id, amount=10.0, expensed_at=date(2026, 1, 1))

        response = client.get('/debits/monthly?year=2025&month=12')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert [d['id'] for d in data['data']] == [dec]

    def test_get_monthly_debits_empty(self, client):
        """Test that a month without debits returns an empty list."""
        response = client.get('/debits/monthly?year=2025&month=6')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['data'] == []
        assert data['total'] == 0

    @pytest.mark.parametrize('query', [
        '',
        '?year=2025',
        '?month=6',
        '?year=abc&month=6',
        '?year=2025&month=0',
        '?year=2025&month=13',
        '?year=0&month=6',
    ])
    def test_get_monthly_debits_invalid_params(self, client, query):
        """Test that missing or out-of-range year/month return 400."""
        response = client.get(f'/debits/monthly{query}')
        assert response.status_code == 400
        assert 'error' in json.loads(response.data)
