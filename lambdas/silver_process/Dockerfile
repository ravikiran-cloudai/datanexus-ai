FROM public.ecr.aws/lambda/python:3.12

# Apply security updates to the base image
RUN dnf upgrade -y --releasever=latest && dnf clean all

# Install Lambda runtime dependencies
COPY lambdas/silver_process/requirements.txt ${LAMBDA_TASK_ROOT}/requirements.txt

RUN pip install --no-cache-dir --only-binary=:all: \
    -r ${LAMBDA_TASK_ROOT}/requirements.txt \
    --target ${LAMBDA_TASK_ROOT}

# Reuse existing transformation scripts
COPY scripts/clean_olist.py \
     scripts/olist_contracts.py \
     scripts/validate_olist.py \
     ${LAMBDA_TASK_ROOT}/scripts/

# Copy data contracts
COPY contracts/olist/ ${LAMBDA_TASK_ROOT}/contracts/olist/

# Copy Lambda handler
COPY lambdas/silver_process/lambda_function.py ${LAMBDA_TASK_ROOT}/

# Enable imports from shared scripts
ENV PYTHONPATH=/var/task/scripts

# Lambda entry point
CMD ["lambda_function.lambda_handler"]