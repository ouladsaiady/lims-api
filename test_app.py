import uuid
from app import app


def test_home():
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert response.get_json()["message"] == "LIMS API connected to MySQL"

def test_get_patients():
    client = app.test_client()

    response = client.get("/patients")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


def test_create_patient():
    client = app.test_client()

    response = client.post("/patients", json={
        "first_name": "Test",
        "last_name": "Patient",
        "date_of_birth": "1995-01-15",
        "medical_record_number": f"MRN-TEST-{uuid.uuid4()}"
    })

    assert response.status_code == 201

    data = response.get_json()

    assert data["first_name"] == "Test"
    assert data["last_name"] == "Patient"
    assert data["medical_record_number"].startswith("MRN-TEST-")



def test_duplicate_patient():
    client = app.test_client()

    unique_mrn = f"MRN-DUP-{uuid.uuid4()}"

    patient_data = {
        "first_name": "Duplicate",
        "last_name": "Patient",
        "date_of_birth": "1990-05-10",
        "medical_record_number": unique_mrn
    }

    first_response = client.post("/patients", json=patient_data)
    assert first_response.status_code == 201

    second_response = client.post("/patients", json=patient_data)

    assert second_response.status_code == 409
    assert second_response.get_json()["error"] == "Medical record number already exists"    

def test_create_patient_invalid_date():
    client = app.test_client()

    response = client.post("/patients", json={
        "first_name": "Test",
        "last_name": "Patient",
        "date_of_birth": "15-01-1995",
        "medical_record_number": f"MRN-TEST-{uuid.uuid4()}"
    })

    assert response.status_code == 400

    data = response.get_json()

    assert data["error"] == "date_of_birth must be in YYYY-MM-DD format"

def test_sample_status_workflow():
    client = app.test_client()

    patient_response = client.post("/patients", json={
        "first_name": "Workflow",
        "last_name": "Patient",
        "date_of_birth": "1990-01-01",
        "medical_record_number": f"MRN-WF-{uuid.uuid4()}"
    })

    assert patient_response.status_code == 201
    patient_id = patient_response.get_json()["id"]

    order_response = client.post("/orders", json={
        "order_number": f"ORD-WF-{uuid.uuid4()}",
        "patient_id": patient_id,
        "status": "PENDING"
    })

    assert order_response.status_code == 201
    order_id = order_response.get_json()["id"]

    sample_response = client.post("/samples", json={
        "sample_number": f"SMP-WF-{uuid.uuid4()}",
        "order_id": order_id,
        "sample_type": "Blood",
        "status": "RECEIVED"
    })

    assert sample_response.status_code == 201
    sample_id = sample_response.get_json()["id"]

    response = client.patch(f"/samples/{sample_id}/status", json={
        "status": "PROCESSING"
    })

    assert response.status_code == 200

    data = response.get_json()

    assert data["previous_status"] == "RECEIVED"
    assert data["status"] == "PROCESSING"

def test_sample_status_workflow():
    client = app.test_client()

    # Create patient
    patient_response = client.post("/patients", json={
        "first_name": "Workflow",
        "last_name": "Patient",
        "date_of_birth": "1990-01-01",
        "medical_record_number": f"MRN-WORKFLOW-{uuid.uuid4()}"
    })

    assert patient_response.status_code == 201
    patient_id = patient_response.get_json()["id"]

    # Create order
    order_response = client.post("/orders", json={
        "order_number": f"ORD-WORKFLOW-{uuid.uuid4()}",
        "patient_id": patient_id,
        "status": "PENDING"
    })

    assert order_response.status_code == 201
    order_id = order_response.get_json()["id"]

    # Create sample
    sample_response = client.post("/samples", json={
        "sample_number": f"SMP-WORKFLOW-{uuid.uuid4()}",
        "order_id": order_id,
        "sample_type": "Blood",
        "status": "RECEIVED"
    })

    assert sample_response.status_code == 201
    sample_id = sample_response.get_json()["id"]

    # Move sample from RECEIVED to PROCESSING
    response = client.patch(
        f"/samples/{sample_id}/status",
        json={
            "status": "PROCESSING"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["previous_status"] == "RECEIVED"
    assert data["status"] == "PROCESSING"


def test_invalid_sample_status_workflow():
    client = app.test_client()

    patient_response = client.post("/patients", json={
        "first_name": "Invalid",
        "last_name": "Workflow",
        "date_of_birth": "1990-01-01",
        "medical_record_number": f"MRN-INVALID-{uuid.uuid4()}"
    })

    patient_id = patient_response.get_json()["id"]

    order_response = client.post("/orders", json={
        "order_number": f"ORD-INVALID-{uuid.uuid4()}",
        "patient_id": patient_id,
        "status": "PENDING"
    })

    order_id = order_response.get_json()["id"]

    sample_response = client.post("/samples", json={
        "sample_number": f"SMP-INVALID-{uuid.uuid4()}",
        "order_id": order_id,
        "sample_type": "Blood",
        "status": "RECEIVED"
    })

    sample_id = sample_response.get_json()["id"]

    response = client.patch(
        f"/samples/{sample_id}/status",
        json={
            "status": "COMPLETED"
        }
    )

    assert response.status_code == 400

    data = response.get_json()

    assert data["error"] == "Invalid workflow transition"
    assert data["current_status"] == "RECEIVED"
    assert data["expected_status"] == "PROCESSING"

def test_get_orders():
    client = app.test_client()

    response = client.get("/orders")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)

def test_get_samples():
    client = app.test_client()

    response = client.get("/samples")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)

def test_get_tests():
    client = app.test_client()

    response = client.get("/tests")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)

def test_get_results():
    client = app.test_client()

    response = client.get("/results")

    assert response.status_code == 200
    assert isinstance(response.get_json(), list)
    
def test_get_patient_not_found():
    client = app.test_client()

    response = client.get("/patients/999999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Patient not found"