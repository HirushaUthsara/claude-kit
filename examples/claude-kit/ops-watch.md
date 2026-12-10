# ops-watch: this machine's projects

Read by the ops-watch skill. One section per project; the heading is the repo folder name.

## my-api-repo

- Vault project: My Product
- Infra store: `~/.claude/projects/<project>/memory/infra/`
- Environments (prod first):
  - prod: subscription `00000000-1111-...`, Log Analytics workspace `my-prod-logs`, Databricks profile `contoso-prod`
  - uat: subscription `00000000-2222-...`, console logs not shipped (use `az containerapp logs show`), Databricks profile `contoso-uat`
- Bundle: folder `pipelines/`, targets `uat`, `prod`
- Drift: daily on weekdays while implementing, weekly otherwise
- Databricks CLI: `wsl -e python3 /mnt/c/Users/you/.claude/claude-kit/bin/dbx_status.py --cli /home/you/.local/bin/databricks`
- Usual run time: 08:30 Europe/London

## my-data-pipeline

- Vault project: My Data Pipeline
- Environments: prod only, Databricks profile `contoso-prod`
- Bundle: folder `.`, targets `prod`
- Drift: weekly
