# Run Strategy 1
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 1

# Run Strategy 2
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 2

# Run All Strategies
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy all

# Run Dashboard
docker run -d \
    --name quant-dashboard \
    -p 5000:5000 \
    quant-trading-system
