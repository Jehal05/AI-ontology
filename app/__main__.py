"""Start the API with: python -m app"""

import uvicorn

from app import config
from app.main import app

if __name__ == "__main__":
    print(f"\n  API docs:  http://{config.HOST}:{config.PORT}/docs")
    print(f"  App data:  {config.data_dir()}")
    print("  Stop with Ctrl+C\n")
    uvicorn.run(app, host=config.HOST, port=config.PORT)
