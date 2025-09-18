FROM public.ecr.aws/lambda/python:3.12-x86_64

COPY ./qualitative_analysis_preprocess/requirements.txt ./
COPY ./common ./

RUN pip install -r requirements.txt -t .

COPY ./qualitative_analysis_preprocess/app.py ./

# Command can be overwritten by providing a different command in the template directly.
CMD ["app.lambda_handler"]
