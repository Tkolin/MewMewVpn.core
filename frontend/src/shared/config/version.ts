declare const __APP_VERSION__: string
declare const __COMMIT_HASH__: string
declare const __BUILD_DATE__: string

export const APP_VERSION = __APP_VERSION__
export const COMMIT_HASH = __COMMIT_HASH__
export const BUILD_DATE = __BUILD_DATE__

export const VERSION_STRING = `v${APP_VERSION} (${COMMIT_HASH})`
