from fastapi.testclient import TestClient
from main import app
import time

client = TestClient(app)
email_testing = f"testing_{int(time.time())}@gmail.com"
password_testing = "azizaziz"

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200

def test_register_api_dinamis():
    response = client.post(
        "/register",
        json={
            "email": email_testing,
            "password": password_testing,
        }
    )
    print(f"\n[LOG API REGISTER] {response.json()}")
    assert response.status_code in [200, 201]

def test_login_api():
    response = client.post(
        "/login", 
        json={ 
            "email": email_testing,
            "password": password_testing
        }
    )
    print(f"\n[LOG API LOGIN] {response.json()}")
    
    assert response.status_code == 200
    assert "access_token" in response.json()