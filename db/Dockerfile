FROM postgres:15

# Install python and postgres build dependencies ONLY for init script
USER root
RUN apt-get update && apt-get install -y python3 python3-pip && \
    rm -rf /var/lib/apt/lists/*

# Copy init scripts
COPY init_db.py /docker-entrypoint-initdb.d/init_db.py

# Back to default Postgres user
USER postgres

# Environment variables
ENV POSTGRES_USER=postgres \
    POSTGRES_PASSWORD=postgres123 \
    POSTGRES_DB=librarydb
