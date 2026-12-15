package com.nuvio.app.core.brand

/**
 * StreamBridge brand identity in one place.
 *
 * StreamBridge Desktop is a branding port of Nuvio Desktop.  Everything that is
 * *visible* to a user as the product identity is defined here so that a future
 * upstream sync only has to keep one file current instead of hunting literals
 * through the tree.  Internal identifiers (the Kotlin package `com.nuvio.app`,
 * the generated `nuvio.composeapp.generated.resources` accessor, Gradle property
 * and environment variable names, and the on-disk preference store names) are
 * deliberately left alone: renaming them buys nothing visible and makes every
 * upstream merge conflict.
 *
 * Attribution is *not* branding.  The GPL-3.0 notice, the upstream project
 * credit, and the third-party service notices keep naming upstream and stay as the
 * upstream licence obligations require.
 */
object StreamBridgeBrand {
    /** Product name shown by the window title, package metadata, and About. */
    const val APP_NAME: String = "StreamBridge"

    /** Name of this desktop build, used for client registration and user agents. */
    const val DESKTOP_APP_NAME: String = "StreamBridge Desktop"

    /** Product motto. */
    const val TAGLINE: String = "Your Media, Your Way"

    /** Footer credit shown under the settings/About screens. */
    const val CREDIT: String = "Made with \u2764\uFE0F by Saif"

    /** Upstream attribution body; this is a licence obligation, not branding. */
    const val UPSTREAM_NAME: String = "Nuvio Desktop"
    const val UPSTREAM_REPOSITORY: String = "https://github.com/NuvioMedia/NuvioDesktop"

    /** Public site, community and support endpoints for StreamBridge. */
    const val WEBSITE: String = "https://streambridgeapp.pages.dev"
    const val TELEGRAM: String = "https://t.me/StreamBridge_App"
    const val DISCORD: String = "https://discord.gg/T9apykrjW"
    const val REPOSITORY: String = "https://github.com/sascio/StreamBridgeDesktop"

    /** Release source used by the in-app updater. */
    const val UPDATE_REPOSITORY_OWNER: String = "sascio"
    const val UPDATE_REPOSITORY_NAME: String = "StreamBridgeDesktop"
}
