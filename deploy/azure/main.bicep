// Azure deployment skeleton for P49. NOT deployed, NOT validated: `az bicep build` was not run.
// Declares the shape only: Container Apps environment, an internal API app, an external UI app, a managed identity and
// a PostgreSQL 16 Flexible Server. Secrets must come from Key Vault references before any real use.
@description('Container image for the API, for example <acr>/p49-api:<tag>.')
param apiImage string
@description('Container image for the UI, for example <acr>/p49-ui:<tag>.')
param uiImage string
@description('Region for all resources.')
param location string = resourceGroup().location
@description('Name prefix for all resources.')
param prefix string = 'p49'
@secure()
@description('PostgreSQL administrator password. Supply from Key Vault at deploy time; never a literal.')
param dbAdminPassword string

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${prefix}-identity'
  location: location
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${prefix}-logs'
  location: location
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30 }
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${prefix}-env'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: { customerId: logs.properties.customerId, sharedKey: logs.listKeys().primarySharedKey }
    }
  }
}

resource db 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: '${prefix}-pg'
  location: location
  sku: { name: 'Standard_B1ms', tier: 'Burstable' }
  properties: {
    version: '16'
    administratorLogin: 'p49admin'
    administratorLoginPassword: dbAdminPassword
    storage: { storageSizeGB: 32 }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
  }
}

resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: '${prefix}-api'
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${identity.id}': {} } }
  properties: {
    managedEnvironmentId: env.id
    configuration: { ingress: { external: false, targetPort: 8000 } }
    template: {
      containers: [
        {
          name: 'api'
          image: apiImage
          env: [
            { name: 'WRITE_DEADLINE_SECONDS', value: '2.0' }
            { name: 'MAX_RETRIES', value: '2' }
            // TODO before use: DATABASE_URL and AUTH_KEYS must come from Key Vault secret references.
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 2 }
    }
  }
}

resource ui 'Microsoft.App/containerApps@2024-03-01' = {
  name: '${prefix}-ui'
  location: location
  properties: {
    managedEnvironmentId: env.id
    configuration: { ingress: { external: true, targetPort: 8080 } }
    template: {
      containers: [ { name: 'ui', image: uiImage, env: [ { name: 'BACKEND_UPSTREAM', value: 'http://${api.properties.configuration.ingress.fqdn}' } ] } ]
      scale: { minReplicas: 0, maxReplicas: 2 }
    }
  }
}

output uiUrl string = 'https://${ui.properties.configuration.ingress.fqdn}'
