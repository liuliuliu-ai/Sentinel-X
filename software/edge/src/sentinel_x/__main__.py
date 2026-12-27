import uvicorn

from sentinel_x.config import settings


def main() -> None:
    uvicorn.run(
        "sentinel_x.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
    )


if __name__ == "__main__":
    main()
