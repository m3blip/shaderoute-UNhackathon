"""AWS Lambda entrypoint. The Function URL sends HTTP events here; mangum adapts them
to the same FastAPI app that uvicorn serves locally. Handler string: app.lambda_handler.handler
"""

from mangum import Mangum

from .main import app

handler = Mangum(app, lifespan="off")
