"""Authentication tests."""
import pytest
from httpx import AsyncClient


class TestAuth:
    """Test authentication endpoints."""

    async def test_signup_success(self, client: AsyncClient):
        """Test successful user signup."""
        response = await client.post("/auth/signup", json={
            "email": "newuser@example.com",
            "password": "SecurePass123!",
            "first_name": "NewUser",
            "date_of_birth": "1995-06-15",
            "city": "Chicago",
            "gender": "nonbinary",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["first_name"] == "NewUser"
        assert "user_id" in data

    async def test_signup_duplicate_email(self, client: AsyncClient, test_user):
        """Test signup with duplicate email fails."""
        response = await client.post("/auth/signup", json={
            "email": "test@example.com",  # Already exists
            "password": "SecurePass123!",
            "first_name": "Another",
            "date_of_birth": "1995-06-15",
            "city": "Chicago",
            "gender": "man",
        })
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()

    async def test_signup_underage(self, client: AsyncClient):
        """Test signup with underage user fails."""
        from datetime import date
        today = date.today()
        # 17 years old
        dob = date(today.year - 17, today.month, today.day).isoformat()

        response = await client.post("/auth/signup", json={
            "email": "teen@example.com",
            "password": "SecurePass123!",
            "first_name": "Teen",
            "date_of_birth": dob,
            "city": "Chicago",
            "gender": "woman",
        })
        assert response.status_code == 400
        assert "18" in response.json()["detail"]

    async def test_signup_invalid_date(self, client: AsyncClient):
        """Test signup with invalid date format."""
        response = await client.post("/auth/signup", json={
            "email": "test@example.com",
            "password": "SecurePass123!",
            "first_name": "Test",
            "date_of_birth": "invalid-date",
            "city": "Chicago",
            "gender": "woman",
        })
        assert response.status_code == 400

    async def test_login_success(self, client: AsyncClient, test_user):
        """Test successful login."""
        response = await client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "TestPass123!",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["user_id"] == str(test_user.id)
        assert data["first_name"] == "Test"

    async def test_login_wrong_password(self, client: AsyncClient, test_user):
        """Test login with wrong password fails."""
        response = await client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "WrongPassword!",
        })
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with nonexistent user fails."""
        response = await client.post("/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "TestPass123!",
        })
        assert response.status_code == 401

    async def test_get_me(self, client: AsyncClient, auth_headers):
        """Test getting current user profile."""
        response = await client.get("/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["first_name"] == "Test"
        assert "age" in data
        assert data["city"] == "New York"

    async def test_get_me_unauthorized(self, client: AsyncClient):
        """Test getting profile without auth fails."""
        response = await client.get("/auth/me")
        assert response.status_code == 401

    async def test_refresh_token(self, client: AsyncClient, test_user, auth_headers):
        """Test token refresh."""
        # First login to get refresh token
        login_response = await client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "TestPass123!",
        })
        # Note: Current implementation doesn't return refresh token in login
        # This would need to be added for full refresh flow
        # For now, test that the endpoint exists
        response = await client.post("/auth/refresh", json={
            "refresh_token": "dummy",
        })
        # Should fail with invalid token
        assert response.status_code == 401

    async def test_magic_link(self, client: AsyncClient):
        """Test magic link request."""
        response = await client.post("/auth/magic-link", json={
            "email": "test@example.com",
        })
        assert response.status_code == 200
        assert "sent" in response.json()["message"].lower()

    async def test_logout(self, client: AsyncClient, auth_headers):
        """Test logout."""
        response = await client.post("/auth/logout", headers=auth_headers)
        assert response.status_code == 200