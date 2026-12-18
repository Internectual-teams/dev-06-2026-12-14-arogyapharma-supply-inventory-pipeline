
# ArogyaPharma Mock API Interface

## Project Overview

This project implements a mock API interface for the ArogyaPharma inventory management system.

It allows different system components to interact with inventory data without requiring a live server or external API.

## Features

- Simulates API request and response handling.
- Supports GET, POST, PUT and DELETE operations.
- Uses Python dictionaries for request and response payloads.
- Reads and writes inventory data using local JSON files.
- Handles invalid requests and missing records.
- Detects duplicate inventory batch IDs.
- Returns structured API responses with status codes.
- Handles JSON file errors gracefully.

## Project Structure

```text
project/
├── main.py
├── inventory_data.json
├── test_main.py
└── README.md
```

## Supported API Operations

| Method | Endpoint | Description |
|---|---|---|
| GET | /inventory | Retrieve all inventory |
| GET | /inventory/MED001 | Retrieve one inventory record |
| POST | /inventory | Add a new inventory record |
| PUT | /inventory/MED001 | Update an existing record |
| DELETE | /inventory/MED001 | Delete an inventory record |

## API Response Format

Every response contains:

- status_code: HTTP-style status code.
- success: Indicates whether the request succeeded.
- data: Returned inventory information.
- message: Description of the operation.
- timestamp: Response creation time.

## Status Codes

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Record created |
| 400 | Invalid request |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Duplicate batch ID |
| 500 | Internal storage error |

## How to Run

Run the application:

```bash
python main.py
```

Run automated tests:

```bash
python -m unittest test_main -v
```

## Testing

The test suite checks:

- Retrieving inventory records.
- Creating new inventory records.
- Updating existing records.
- Deleting inventory records.
- Duplicate batch ID handling.
- Invalid request payloads.
- Invalid endpoints and methods.
- JSON file errors.
- Response structure.
- Local JSON storage.

## Design Decisions

- A single mock request function handles different API operations.
- Dictionaries provide simple and structured payload handling.
- JSON files provide local persistent storage.
- Standardized responses make integration easier.
- Error handling prevents common storage and request errors.
- Python's built-in unittest module provides automated testing without external dependencies.

## Limitations

This is a local mock API, not a live HTTP server. It does not provide network communication, authentication or concurrent request handling.

## Conclusion

The mock API provides a simple interface for interacting with ArogyaPharma inventory data and allows other system components to test inventory operations without depending on an external server.
