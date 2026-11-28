# Negative and Weight-Sum Tests

Tests rejection of invalid clusters, bad SPIFFE prefixes, out-of-range timeouts/retries, and weight sums not equal to 100.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
