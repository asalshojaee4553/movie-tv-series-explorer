"""Open a local copy of Pardeh on a free loopback port."""
import webbrowser

from werkzeug.serving import make_server

from app import app


def main():
    with make_server("127.0.0.1", 0, app, threaded=True) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Pardeh: {url}", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()
