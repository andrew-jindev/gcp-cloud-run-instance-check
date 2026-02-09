#!/bin/bash

# Cloud Run Instance Check Execution Script

echo "=========================================="
echo "Starting Cloud Run Instance Status Check"
echo "Time: $(date)"
echo "=========================================="

# 1. Check if gcloud is installed
if ! command -v gcloud &> /dev/null
then
    echo "Error: gcloud CLI is not installed. Please install it first."
    exit 1
fi

# 2. Check if authenticated
ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
if [ -z "$ACCOUNT" ]; then
    echo "Error: No active GCP account found. Please run 'gcloud auth login'."
    exit 1
fi

echo "Using GCP Account: $ACCOUNT"

# 3. Run the Python script
python3 check_instances.py

if [ $? -eq 0 ]; then
    echo "=========================================="
    echo "Check completed successfully."
    echo "=========================================="
else
    echo "=========================================="
    echo "Check failed with errors."
    echo "=========================================="
    exit 1
fi
