# Deterministic Artifact Generation

Shows how sorted JSON keys in `generated/<cluster>/*.tfvars.json` and `generated/envoy-bootstrap/*.envoy.json` keep diffs clean.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
