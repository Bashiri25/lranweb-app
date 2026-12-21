/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_PLATFORM_ADMIN_PATH?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
