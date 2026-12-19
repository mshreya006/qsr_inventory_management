
# Use a lightweight Python image
FROM python:3.12-slim

# Set the working directory
WORKDIR /app

# Copy the Python application
COPY qsr_inventory.py .

# Configure input and output paths
ENV INPUT_FILE=/data/daily_inventory.csv
ENV OUTPUT_FILE=/output/inventory_report.txt

# Run the application
CMD ["python", "qsr_inventory.py"]
