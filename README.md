# QSR Inventory Monitoring System

## Overview
A Python-based inventory monitoring application that analyses QSR inventory records, identifies stock discrepancies, and generates a daily inventory report.

The application is Dockerized to provide a consistent and portable execution environment.

## Technologies Used
- Python 3.12
- Docker
- CSV for input data

## Project Structure
```text
qsr-inventory/
├── qsr_inventory.py
├── daily_inventory.csv
├── inventory_report.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
├── requirements.txt
├── README.md
└── output/
    └── inventory_report.txt
```

## Docker Setup

### 1. Build the Docker Image
```bash
docker build -t qsr-inventory .
```

### 2. Create the Output Directory
```powershell
mkdir output
```

### 3. Run the Docker Container
```powershell
docker run --name qsr-container `
  -v "${PWD}/daily_inventory.csv:/data/daily_inventory.csv" `
  -v "${PWD}/output:/output" `
  -e INPUT_FILE=/data/daily_inventory.csv `
  -e OUTPUT_FILE=/output/inventory_report.txt `
  qsr-inventory
```

### 4. View the Generated Report
```powershell
Get-Content .\output\inventory_report.txt
```

## Environment Variables

| Variable | Description |
|---|---|
| `INPUT_FILE` | Path to the input CSV file |
| `OUTPUT_FILE` | Path where the inventory report is generated |

Default values are used if these environment variables are not provided.

## Output
The application generates `inventory_report.txt` containing the daily inventory monitoring results and identified stock discrepancies.