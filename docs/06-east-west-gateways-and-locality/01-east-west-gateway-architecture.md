# East-West Gateway Architecture

Covers dedicated SNI auto-passthrough gateways on port `15443` (`istio-manifests/eastwest-gateway.yaml`).

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
