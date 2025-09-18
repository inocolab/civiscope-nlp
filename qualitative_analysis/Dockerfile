FROM public.ecr.aws/lambda/python:3.10

COPY ./qualitative_analysis/requirements.txt ./
COPY ./common ./

RUN pip install -r requirements.txt -t .

COPY ./qualitative_analysis/app.py ./

# Command can be overwritten by providing a different command in the template directly.
CMD ["app.lambda_handler"]
