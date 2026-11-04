from pathlib import Path

import uvicorn

from aegir_hotel.core.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "aegir_hotel.app:create_app",
        factory=True,
        port=settings.port,
        reload=True,
        reload_dirs=[str(Path(__file__).parent)],
    )


if __name__ == "__main__":
    main()
