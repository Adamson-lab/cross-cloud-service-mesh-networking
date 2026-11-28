# Cross-Cloud Service Mesh Overview

Explains how `mesh-services/*.yaml` defines workload bindings across `aws-eks`, `azure-aks`, and `gcp-gke`.

## Reference

- Mesh service manifests live in `mesh-services/*.yaml` and follow `schema/mesh_service.schema.json`.
- Defaults live in `config/mesh_defaults.json`.
- Run `PYTHONPATH=src python3 -m meshctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
