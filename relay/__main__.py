import sys

from .demo import run_demo

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        from .dashboard import serve
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8765)
    else:
        run_demo()
