# Contributing

1. Add or update service manifests under `mesh-services/*.yaml`.
2. Ensure `traffic_weight` values across clusters for each `(namespace, service_id)` sum to `100`.
3. Run `PYTHONPATH=src python3 -m meshctl.cli validate`, `PYTHONPATH=src python3 -m meshctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a pull request.
