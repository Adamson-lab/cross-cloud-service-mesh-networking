# Doctor Script Checks

Documents `scripts/doctor.py` verification of `config/mesh_defaults.json`, `schema/mesh_service.schema.json`, and `mesh-services/*.yaml`.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
