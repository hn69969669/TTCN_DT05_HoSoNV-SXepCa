"""Run the production/staging WSGI service, without provisioning or modifying the database."""

import argparse
import os


SETTINGS = "config.settings_production"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8020)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("--port must be in 1024..65535.")
    if os.environ.get("DJANGO_SETTINGS_MODULE", SETTINGS) != SETTINGS:
        parser.error("Unset DJANGO_SETTINGS_MODULE or select config.settings_production.")
    os.environ["DJANGO_SETTINGS_MODULE"] = SETTINGS

    from django.core.wsgi import get_wsgi_application
    from waitress import serve

    serve(
        get_wsgi_application(), host="127.0.0.1", port=args.port, expose_tracebacks=False,
        trusted_proxy="127.0.0.1", trusted_proxy_count=1,
        trusted_proxy_headers={"x-forwarded-proto"}, clear_untrusted_proxy_headers=True,
    )


if __name__ == "__main__":
    main()
