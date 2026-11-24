"""Convenience launcher: `python main.py` starts the dev server.

Equivalent to: uvicorn app.main:app --reload
"""

import uvicorn


def main() -> None:
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
