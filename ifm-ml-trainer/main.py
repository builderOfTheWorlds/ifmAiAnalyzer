"""
Main entry point for IFM ML Trainer service.
"""
import sys
import uvicorn
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils import load_config


def main():
    """Start the ML Trainer service"""
    # Load configuration
    config = load_config()
    
    # Run uvicorn server
    uvicorn.run(
        "src.api.app:app",
        host=config.server.host,
        port=config.server.port,
        workers=config.server.workers,
        reload=config.server.reload,
        log_level=config.logging.level.lower()
    )


if __name__ == "__main__":
    main()
