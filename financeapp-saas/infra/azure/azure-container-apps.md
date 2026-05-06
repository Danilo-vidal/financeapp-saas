# Deploy Azure Container Apps

## Recursos sugeridos

- Resource Group: rg-financeapp
- Azure Container Registry: acrfinanceapp
- Azure Container Apps Environment: cae-financeapp
- Azure Database for PostgreSQL Flexible Server
- Azure Key Vault para segredos

## Fluxo resumido

```bash
az login
az group create -n rg-financeapp -l brazilsouth
az acr create -g rg-financeapp -n acrfinanceapp --sku Basic
az acr login -n acrfinanceapp
```

Build e push:

```bash
docker build -t acrfinanceapp.azurecr.io/financeapp-backend:latest ./backend
docker build -t acrfinanceapp.azurecr.io/financeapp-frontend:latest ./frontend

docker push acrfinanceapp.azurecr.io/financeapp-backend:latest
docker push acrfinanceapp.azurecr.io/financeapp-frontend:latest
```

Em produção, use Azure PostgreSQL em vez do container postgres local.
