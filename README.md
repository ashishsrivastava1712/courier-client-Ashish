# Courier Partner Integration Client (Ashish Srivastava)

A clean, reusable Python client library for integrating with the FastShip Courier REST API (Milestones M1 through M6).

## Tech Stack
- Python 3.11+
- `requests` for HTTP communication
- `pytest` and `responses` for offline HTTP unit testing
- `ruff`, `black`, and `mypy` for code quality and strict typing

## Project Structure
- `m1_explore_http.py` - Standalone HTTP basics script (status codes, headers, JSON POST)
- `src/courier_client/` - Core package (`client.py`, `models.py`, `errors.py`)
- `tests/` - Unit tests and manual configuration check script

## Local Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
```
