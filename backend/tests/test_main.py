from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200

def test_register_api():
    response = client.post(
        "/register",
        json={
            "email": "umarabziz2@gmail.com", 
            "password": "azizaziz",
        }
    )
    assert response.status_code in [200, 201]

def test_login_api():
    # Contoh pengujian endpoint login (asumsi Anda punya endpoint /login)
    response = client.post("/login", json={"email": "umarabziz2@gmail.com", "password": "azizaziz"})
    assert response.status_code == 200
    assert "access_token" in response.json()