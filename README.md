# LIMS API

A Laboratory Information Management System REST API built with Flask and MySQL.

## Features

- Patient management
- Laboratory orders
- Sample tracking
- Laboratory tests
- Test results
- Sample workflow status
- Test workflow status
- Result workflow status
- MySQL database integration
- Input validation
- Duplicate record protection
- Automated testing with pytest
- Swagger / OpenAPI documentation

## Workflow

Patient → Order → Sample → Test → Result

### Sample Workflow

RECEIVED → PROCESSING → TESTING → COMPLETED

### Test Workflow

ORDERED → IN_PROGRESS → COMPLETED

### Result Workflow

PRELIMINARY → FINAL

## Technologies

- Python
- Flask
- Flask-SQLAlchemy
- MySQL
- PyMySQL
- pytest
- Swagger / OpenAPI
- Postman
- Git

## API Documentation

After starting the application, Swagger UI is available at:

http://127.0.0.1:5000/docs

## Run the Project

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate