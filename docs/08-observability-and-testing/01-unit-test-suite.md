# Unit Test Suite

Covers `validate_mesh_service`, `validate_service_weight_totals`, `compile_mesh`, `MeshAuditLedger`, and `run_doctor` in `tests/test_meshctl.py`.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
