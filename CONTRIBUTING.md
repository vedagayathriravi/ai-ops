# Contributing

Create a focused branch from `main`, keep credentials and datasets out of commits,
and include tests for behavior changes. Before opening a pull request, run:

```bash
python -m compileall -q backend/app dashboard
cd backend && pytest -q
docker compose config --quiet
```

Describe the operational impact, configuration changes, data migrations, and
verification performed in the pull request. Generated ETL data and FAISS indexes
must not be committed.
