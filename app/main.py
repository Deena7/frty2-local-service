from fastapi import FastAPI

app = FastAPI(title="frty2-local-service", version="1.0.0")


@app.get("/")
def service_info() -> dict[str, str]:
    return {
        "name": "frty2-local-service",
        "version": app.version,
        "status": "running",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}
