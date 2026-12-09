FROM gcc:14-bookworm AS build
WORKDIR /build
COPY Makefile ./
COPY src ./src
RUN make

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /build/telemetry /app/telemetry
COPY data/telemetry_100.csv /app/data/telemetry_100.csv
ENTRYPOINT ["/app/telemetry"]
CMD ["/app/data/telemetry_100.csv"]
