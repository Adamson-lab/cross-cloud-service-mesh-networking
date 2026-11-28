# Ledger Tamper Tests

Verifies that mutating a chained entry causes `MeshAuditLedger.verify()` to return `False`.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
