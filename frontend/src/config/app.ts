// src/config/app.ts
export const APP_CONFIG = {
  name: import.meta.env.VITE_APP_NAME || 'Default Archive',
  symbol: 'folder_managed',
  motto: import.meta.env.VITE_APP_MOTTO || 'Smart Archiving System',
  shortName: 'AP',
  description: import.meta.env.VITE_APP_DESCRIPTION || 'Document Classification System',
  version: '1.0.0',
}
