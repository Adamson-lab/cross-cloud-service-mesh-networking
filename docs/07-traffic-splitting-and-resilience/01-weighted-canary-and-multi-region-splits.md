# Weighted Canary and Multi-Region Splits

Covers `50/30/20` and `70/30` cross-cluster weight distributions in `mesh-services/*.yaml`.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
