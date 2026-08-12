from flask_swagger_ui import get_swaggerui_blueprint
import os
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

SWAGGER_URL = "/docs"
API_URL = "/static/swagger.json"

swagger_ui = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={
        "app_name": "LIMS API"
    }
)

app.register_blueprint(swagger_ui, url_prefix=SWAGGER_URL)

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    medical_record_number = db.Column(db.String(50), unique=True, nullable=False)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(50), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    status = db.Column(db.String(50), nullable=False, default="PENDING")

    patient = db.relationship("Patient", backref="orders")

    created_at = db.Column(
            db.DateTime,
            nullable=False,
            default=lambda: datetime.now(timezone.utc)
    )

class Sample(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sample_number = db.Column(db.String(50), unique=True, nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    sample_type = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), nullable=False, default="RECEIVED")

    order = db.relationship("Order", backref="samples")

    created_at = db.Column(
                db.DateTime,
                nullable=False,
                default=lambda: datetime.now(timezone.utc)
    )

class Test(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    test_code = db.Column(db.String(50), nullable=False)
    test_name = db.Column(db.String(100), nullable=False)
    sample_id = db.Column(db.Integer, db.ForeignKey("sample.id"), nullable=False)
    status = db.Column(db.String(50), nullable=False, default="ORDERED")

    sample = db.relationship("Sample", backref="tests")

    created_at = db.Column(
                db.DateTime,
                nullable=False,
                default=lambda: datetime.now(timezone.utc)
    )

class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey("test.id"), nullable=False)
    result_value = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(50))
    reference_range = db.Column(db.String(100))
    status = db.Column(db.String(50), nullable=False, default="PRELIMINARY")

    test = db.relationship("Test", backref="results")

    created_at = db.Column(
               db.DateTime,
               nullable=False,
               default=lambda: datetime.now(timezone.utc)
    ) 

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "LIMS API connected to MySQL"
    }), 200

@app.route("/patients", methods=["POST"])
def create_patient():
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400
    
    required_fields = [
        "first_name",
        "last_name",
        "date_of_birth",
        "medical_record_number"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    for field in required_fields:
        if not str(data[field]).strip():
            return jsonify({
                "error": f"{field} cannot be empty"
            }), 400
        
    try:
        date_of_birth = datetime.strptime(
            data["date_of_birth"],
            "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({
            "error": "date_of_birth must be in YYYY-MM-DD format"
        }), 400

    existing_patient = Patient.query.filter_by(
        medical_record_number=data["medical_record_number"]
    ).first()

    if existing_patient:
        return jsonify({
            "error": "Medical record number already exists"
        }), 409
    
    patient = Patient(
        first_name=data["first_name"],
        last_name=data["last_name"],
        date_of_birth=date_of_birth,
        medical_record_number=data["medical_record_number"]
    )

    db.session.add(patient)
    db.session.commit()

    return jsonify({
        "id": patient.id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "date_of_birth": str(patient.date_of_birth),
        "medical_record_number": patient.medical_record_number
    }), 201

@app.route("/patients", methods=["GET"])
def get_patients():
    patients = Patient.query.all()

    patient_list = []

    for patient in patients:
        patient_list.append({
            "id": patient.id,
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "date_of_birth": str(patient.date_of_birth),
            "medical_record_number": patient.medical_record_number,
            "created_at": patient.created_at.isoformat()
        })

    return jsonify(patient_list), 200

@app.route("/patients/<int:id>", methods=["GET"])
def get_patient(id):
    patient = db.session.get(Patient, id)

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    return jsonify({
        "id": patient.id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "date_of_birth": str(patient.date_of_birth),
        "medical_record_number": patient.medical_record_number
    }), 200

@app.route("/patients/<int:id>", methods=["PUT"])
def update_patient(id):
    patient = db.session.get(Patient, id)

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_fields = [
        "first_name",
        "last_name",
        "date_of_birth",
        "medical_record_number"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    patient.first_name = data["first_name"]
    patient.last_name = data["last_name"]
    patient.date_of_birth = data["date_of_birth"]
    patient.medical_record_number = data["medical_record_number"]

    db.session.commit()

    return jsonify({
        "id": patient.id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "date_of_birth": str(patient.date_of_birth),
        "medical_record_number": patient.medical_record_number
    }), 200

@app.route("/patients/<int:id>", methods=["DELETE"])
def delete_patient(id):
    patient = db.session.get(Patient, id)

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    db.session.delete(patient)
    db.session.commit()

    return jsonify({
        "message": "Patient deleted successfully"
    }), 200

@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_fields = [
        "order_number",
        "patient_id"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    patient = db.session.get(Patient, data["patient_id"])

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    existing_order = Order.query.filter_by(
        order_number=data["order_number"]
    ).first()

    if existing_order:
        return jsonify({
            "error": "Order number already exists"
    }), 409

    allowed_order_statuses = [
        "PENDING",
        "IN_PROGRESS",
        "COMPLETED"
    ]   

    order_status = data.get("status", "PENDING").upper()

    if order_status not in allowed_order_statuses:
        return jsonify({
            "error": "Invalid order status",
            "allowed_statuses": allowed_order_statuses
        }), 400

    order = Order(
        order_number=data["order_number"],
        patient_id=data["patient_id"],
        status=order_status
    )

    db.session.add(order)
    db.session.commit()

    return jsonify({
        "id": order.id,
        "order_number": order.order_number,
        "patient_id": order.patient_id,
        "status": order.status
    }), 201

@app.route("/orders", methods=["GET"])
def get_orders():
    orders = Order.query.all()

    order_list = []

    for order in orders:
        order_list.append({
            "id": order.id,
            "order_number": order.order_number,
            "patient_id": order.patient_id,
            "patient_name": f"{order.patient.first_name} {order.patient.last_name}",
            "status": order.status,
            "created_at": order.created_at.isoformat()
        })

    return jsonify(order_list), 200

@app.route("/orders/<int:id>", methods=["GET"])
def get_order(id):
    order = db.session.get(Order, id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    return jsonify({
        "id": order.id,
        "order_number": order.order_number,
        "patient_id": order.patient_id,
        "patient_name": f"{order.patient.first_name} {order.patient.last_name}",
        "status": order.status
    }), 200

@app.route("/patients/<int:id>/orders", methods=["GET"])
def get_patient_orders(id):
    patient = db.session.get(Patient, id)

    if not patient:
        return jsonify({
            "error": "Patient not found"
        }), 404

    orders = []

    for order in patient.orders:
        orders.append({
            "id": order.id,
            "order_number": order.order_number,
            "status": order.status
        })

    return jsonify({
        "patient_id": patient.id,
        "patient_name": f"{patient.first_name} {patient.last_name}",
        "orders": orders
    }), 200

@app.route("/samples", methods=["POST"])
def create_sample():
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_fields = [
        "sample_number",
        "order_id",
        "sample_type"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    order = db.session.get(Order, data["order_id"])

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    existing_sample = Sample.query.filter_by(
        sample_number=data["sample_number"]
    ).first()

    if existing_sample:
        return jsonify({
            "error": "Sample number already exists"
    }), 409

    allowed_sample_statuses = [
    "RECEIVED",
    "PROCESSING",
    "TESTING",
    "COMPLETED"
    ]

    sample_status = data.get("status", "RECEIVED").upper()

    if sample_status not in allowed_sample_statuses:
        return jsonify({
            "error": "Invalid sample status",
            "allowed_statuses": allowed_sample_statuses
        }), 400

    sample = Sample(
        sample_number=data["sample_number"],
        order_id=data["order_id"],
        sample_type=data["sample_type"],
        status=sample_status
    )

    db.session.add(sample)
    db.session.commit()

    return jsonify({
        "id": sample.id,
        "sample_number": sample.sample_number,
        "order_id": sample.order_id,
        "sample_type": sample.sample_type,
        "status": sample.status
    }), 201

@app.route("/samples", methods=["GET"])
def get_samples():
    status = request.args.get("status")

    if status:
        samples = Sample.query.filter_by(status=status.upper()).all()
    else:
        samples = Sample.query.all()

    sample_list = []

    for sample in samples:
        sample_list.append({
            "id": sample.id,
            "sample_number": sample.sample_number,
            "order_id": sample.order_id,
            "order_number": sample.order.order_number,
            "patient_id": sample.order.patient_id,
            "patient_name": f"{sample.order.patient.first_name} {sample.order.patient.last_name}",
            "sample_type": sample.sample_type,
            "status": sample.status,
            "created_at": sample.created_at.isoformat()
        })

    return jsonify(sample_list), 200

@app.route("/samples/<int:id>", methods=["GET"])
def get_sample(id):
    sample = db.session.get(Sample, id)

    if not sample:
        return jsonify({
            "error": "Sample not found"
        }), 404

    return jsonify({
        "id": sample.id,
        "sample_number": sample.sample_number,
        "order_id": sample.order_id,
        "order_number": sample.order.order_number,
        "patient_id": sample.order.patient_id,
        "patient_name": f"{sample.order.patient.first_name} {sample.order.patient.last_name}",
        "sample_type": sample.sample_type,
        "status": sample.status
    }), 200

@app.route("/samples/<int:id>/status", methods=["PATCH"])
def update_sample_status(id):
    sample = db.session.get(Sample, id)

    if not sample:
        return jsonify({
            "error": "Sample not found"
        }), 404

    data = request.get_json()

    if not data or "status" not in data:
        return jsonify({
            "error": "status is required"
        }), 400

    new_status = data["status"].upper()

    workflow = {
        "RECEIVED": "PROCESSING",
        "PROCESSING": "TESTING",
        "TESTING": "COMPLETED"
    }

    current_status = sample.status

    if current_status == "COMPLETED":
        return jsonify({
            "error": "Sample is already completed"
        }), 400

    expected_status = workflow.get(current_status)

    if new_status != expected_status:
        return jsonify({
            "error": "Invalid workflow transition",
            "current_status": current_status,
            "expected_status": expected_status
        }), 400

    sample.status = new_status
    db.session.commit()

    return jsonify({
        "id": sample.id,
        "sample_number": sample.sample_number,
        "previous_status": current_status,
        "status": sample.status
    }), 200

@app.route("/orders/<int:id>/samples", methods=["GET"])
def get_order_samples(id):
    order = db.session.get(Order, id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    samples = []

    for sample in order.samples:
        samples.append({
            "id": sample.id,
            "sample_number": sample.sample_number,
            "sample_type": sample.sample_type,
            "status": sample.status
        })

    return jsonify({
        "order_id": order.id,
        "order_number": order.order_number,
        "patient_name": f"{order.patient.first_name} {order.patient.last_name}",
        "samples": samples
    }), 200

@app.route("/orders/<int:id>/results", methods=["GET"])
def get_order_results(id):
    order = db.session.get(Order, id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    results = []

    for sample in order.samples:
        for test in sample.tests:
            for result in test.results:
                results.append({
                    "result_id": result.id,
                    "test_id": test.id,
                    "test_code": test.test_code,
                    "test_name": test.test_name,
                    "sample_number": sample.sample_number,
                    "result_value": result.result_value,
                    "unit": result.unit,
                    "reference_range": result.reference_range,
                    "status": result.status
                })

    return jsonify({
        "order_id": order.id,
        "order_number": order.order_number,
        "patient_name": f"{order.patient.first_name} {order.patient.last_name}",
        "results": results
    }), 200

@app.route("/tests", methods=["POST"])
def create_test():
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_fields = [
        "test_code",
        "test_name",
        "sample_id"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    sample = Sample.query.get(data["sample_id"])

    if not sample:
        return jsonify({
            "error": "Sample not found"
        }), 404

    allowed_test_statuses = [
    "ORDERED",
    "IN_PROGRESS",
    "COMPLETED"
    ]

    test_status = data.get("status", "ORDERED").upper()

    if test_status not in allowed_test_statuses:
        return jsonify({
            "error": "Invalid test status",
            "allowed_statuses": allowed_test_statuses
        }), 400

    test = Test(
        test_code=data["test_code"],
        test_name=data["test_name"],
        sample_id=data["sample_id"],
        status=test_status
    )

    db.session.add(test)
    db.session.commit()

    return jsonify({
        "id": test.id,
        "test_code": test.test_code,
        "test_name": test.test_name,
        "sample_id": test.sample_id,
        "status": test.status
    }), 201

@app.route("/tests", methods=["GET"])
def get_tests():
    tests = Test.query.all()

    test_list = []

    for test in tests:
        test_list.append({
            "id": test.id,
            "test_code": test.test_code,
            "test_name": test.test_name,
            "sample_id": test.sample_id,
            "sample_number": test.sample.sample_number,
            "order_number": test.sample.order.order_number,
            "patient_name": f"{test.sample.order.patient.first_name} {test.sample.order.patient.last_name}",
            "status": test.status,
            "created_at": test.created_at.isoformat()
        })

    return jsonify(test_list), 200

@app.route("/tests/<int:id>", methods=["GET"])
def get_test(id):
    test = db.session.get(Test, id)

    if not test:
        return jsonify({
            "error": "Test not found"
        }), 404

    return jsonify({
        "id": test.id,
        "test_code": test.test_code,
        "test_name": test.test_name,
        "sample_id": test.sample_id,
        "sample_number": test.sample.sample_number,
        "order_number": test.sample.order.order_number,
        "patient_name": f"{test.sample.order.patient.first_name} {test.sample.order.patient.last_name}",
        "status": test.status
    }), 200

@app.route("/tests/<int:id>/status", methods=["PATCH"])
def update_test_status(id):
    test = db.session.get(Test, id)

    if not test:
        return jsonify({
            "error": "Test not found"
        }), 404

    data = request.get_json()

    if not data or "status" not in data:
        return jsonify({
            "error": "status is required"
        }), 400

    workflow = {
        "ORDERED": "IN_PROGRESS",
        "IN_PROGRESS": "COMPLETED"
    }

    current_status = test.status
    new_status = data["status"].upper()

    if current_status == "COMPLETED":
        return jsonify({
            "error": "Test is already completed"
        }), 400

    expected_status = workflow.get(current_status)

    if new_status != expected_status:
        return jsonify({
            "error": "Invalid workflow transition",
            "current_status": current_status,
            "expected_status": expected_status
        }), 400

    test.status = new_status
    db.session.commit()

    return jsonify({
        "id": test.id,
        "test_code": test.test_code,
        "previous_status": current_status,
        "status": test.status
    }), 200

@app.route("/samples/<int:id>/tests", methods=["GET"])
def get_sample_tests(id):
    sample = db.session.get(Sample, id)

    if not sample:
        return jsonify({
            "error": "Sample not found"
        }), 404

    tests = []

    for test in sample.tests:
        tests.append({
            "id": test.id,
            "test_code": test.test_code,
            "test_name": test.test_name,
            "status": test.status
        })

    return jsonify({
        "sample_id": sample.id,
        "sample_number": sample.sample_number,
        "order_number": sample.order.order_number,
        "patient_name": f"{sample.order.patient.first_name} {sample.order.patient.last_name}",
        "tests": tests
    }), 200

@app.route("/results", methods=["POST"])
def create_result():
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    required_fields = [
        "test_id",
        "result_value"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    test = Test.query.get(data["test_id"])

    if not test:
        return jsonify({
            "error": "Test not found"
        }), 404

    allowed_result_statuses = [
    "PRELIMINARY",
    "FINAL"
    ]

    result_status = data.get("status", "PRELIMINARY").upper()

    if result_status not in allowed_result_statuses:
        return jsonify({
            "error": "Invalid result status",
            "allowed_statuses": allowed_result_statuses
        }), 400

    result = Result(
        test_id=data["test_id"],
        result_value=data["result_value"],
        unit=data.get("unit"),
        reference_range=data.get("reference_range"),
        status=result_status
    )

    db.session.add(result)
    db.session.commit()

    return jsonify({
        "id": result.id,
        "test_id": result.test_id,
        "result_value": result.result_value,
        "unit": result.unit,
        "reference_range": result.reference_range,
        "status": result.status
    }), 201

@app.route("/results", methods=["GET"])
def get_results():
    results = Result.query.all()

    result_list = []

    for result in results:
        result_list.append({
            "id": result.id,
            "result_value": result.result_value,
            "unit": result.unit,
            "reference_range": result.reference_range,
            "status": result.status,
            "test_id": result.test_id,
            "test_code": result.test.test_code,
            "test_name": result.test.test_name,
            "sample_number": result.test.sample.sample_number,
            "order_number": result.test.sample.order.order_number,
            "patient_name": f"{result.test.sample.order.patient.first_name} {result.test.sample.order.patient.last_name}",
            "created_at": result.created_at.isoformat()
        })

    return jsonify(result_list), 200

@app.route("/results/<int:id>", methods=["GET"])
def get_result(id):
    result = db.session.get(Result, id)

    if not result:
        return jsonify({
            "error": "Result not found"
        }), 404

    return jsonify({
        "id": result.id,
        "result_value": result.result_value,
        "unit": result.unit,
        "reference_range": result.reference_range,
        "status": result.status,
        "test_id": result.test_id,
        "test_code": result.test.test_code,
        "test_name": result.test.test_name,
        "sample_number": result.test.sample.sample_number,
        "order_number": result.test.sample.order.order_number,
        "patient_name": f"{result.test.sample.order.patient.first_name} {result.test.sample.order.patient.last_name}"
    }), 200

@app.route("/results/<int:id>/status", methods=["PATCH"])
def update_result_status(id):
    result = db.session.get(Result, id)

    if not result:
        return jsonify({
            "error": "Result not found"
        }), 404

    data = request.get_json()

    if not data or "status" not in data:
        return jsonify({
            "error": "status is required"
        }), 400

    current_status = result.status
    new_status = data["status"].upper()

    if current_status == "FINAL":
        return jsonify({
            "error": "Result is already final"
        }), 400

    if current_status != "PRELIMINARY" or new_status != "FINAL":
        return jsonify({
            "error": "Invalid workflow transition",
            "current_status": current_status,
            "expected_status": "FINAL"
        }), 400

    result.status = new_status
    db.session.commit()

    return jsonify({
        "id": result.id,
        "test_id": result.test_id,
        "previous_status": current_status,
        "status": result.status
    }), 200





with app.app_context():
    db.create_all()
    
if __name__ == "__main__":
    app.run(debug=True)