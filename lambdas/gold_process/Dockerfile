FROM public.ecr.aws/lambda/python:3.12

# Apply security updates to the base image
RUN dnf upgrade -y --releasever=latest && dnf clean all

COPY lambdas/gold_process/requirements.txt ${LAMBDA_TASK_ROOT}/

RUN pip install --no-cache-dir --only-binary=:all: \
    -r ${LAMBDA_TASK_ROOT}/requirements.txt \
    --target ${LAMBDA_TASK_ROOT}

COPY lambdas/gold_process/lambda_function.py ${LAMBDA_TASK_ROOT}/

COPY scripts/gold_olist.py ${LAMBDA_TASK_ROOT}/scripts/

COPY sql/gold/ ${LAMBDA_TASK_ROOT}/sql/gold/

ENV PYTHONPATH=/var/task/scripts

CMD ["lambda_function.lambda_handler"]