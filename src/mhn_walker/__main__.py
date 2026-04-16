# src/mhn_walker/__main__.py
import uvicorn
from mhn_walker.config import Config


def main():
    cfg = Config()
    uvicorn.run("mhn_walker.app:create_app", factory=True, host=cfg.host, port=cfg.port)


if __name__ == "__main__":
    main()
