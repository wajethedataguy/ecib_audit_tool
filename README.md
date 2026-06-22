# ECIB Audit Platform

Desktop wrapper for the existing `ecib_analytics_v3.py` audit engine.

## Design Boundary

The original audit engine is copied into:

```text
engine/ecib_analytics_v3.py
```

The desktop application calls the existing engine functions:

- `split_ecib_csv`
- `load_split_files`
- `run_ecib_audit`

No observation rule, regulatory validation, audit calculation, or Excel export logic is rewritten in the UI layer.

## Run

```text
cd ecib_audit_tool
python -m pip install -r requirements.txt
python main.py
```

## Application Areas

- Dashboard
- Data Ingestion
- Workspace Manager
- Splitting Module
- Audit Configuration
- Audit Execution
- Results Dashboard
- Excel Export
- Application Logs

## Workspace

Registered files are copied into:

```text
workspace/months/<month>/
    raw/
    splits/
    processed/
    reports/
```

The registry is stored at:

```text
workspace/registry.json
```

Generated Excel workbooks are stored in:

```text
reports/
```
