FROM python:3.12-slim

WORKDIR /app

# The tool uses only the standard library, so there is nothing to install.

COPY cli.py organize.py backup.py clean.py ./

# Run as a normal user instead of root.

RUN useradd --create-home appuser
USER appuser

ENTRYPOINT ["python", "cli.py"]
CMD ["--help"]
