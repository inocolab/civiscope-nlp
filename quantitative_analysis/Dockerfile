FROM public.ecr.aws/lambda/python:3.12-x86_64

COPY ./quantitative_analysis/requirements.txt ./
COPY ./common ./

RUN pip install -r requirements.txt -t .

COPY ./quantitative_analysis/app.py ./

# Command can be overwritten by providing a different command in the template directly.
CMD ["app.lambda_handler"]
