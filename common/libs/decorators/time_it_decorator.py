from functools import wraps
from time import time

from aws_lambda_powertools import Logger

logger = Logger(level="INFO")


def time_it(f):
    @wraps(f)
    def wrap(*args, **kw):
        ts = time()
        result = f(*args, **kw)
        te = time()
        logger.info("func:%r took: %2.4f sec" % (f.__name__, te - ts))
        return result

    return wrap
